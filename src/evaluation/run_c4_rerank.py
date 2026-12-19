import csv
import json
import os
import pathlib
import re
import time
from dotenv import load_dotenv
from google import genai
from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer

load_dotenv()

EVAL_CSV = pathlib.Path("data/eval_questions.csv")
STRUCT_JSON = pathlib.Path("data/chunks_json/chunks_structure.json")
DETAIL_123_CSV = pathlib.Path("data/eval_results_detail.csv")
DETAIL_C4_CSV = pathlib.Path("data/eval_results_c4.csv")
SUMMARY_CSV = pathlib.Path("data/eval_summary.csv")

EMBED_MODEL = "intfloat/multilingual-e5-small"
RERANK_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
GEMINI_MODEL = "gemini-3.5-flash-lite"

TOP_K_RETRIEVE = 15
TOP_K_FINAL = 5
RERANK_THRESHOLD = -2.0  # Duoi nguong nay -> tu choi tra loi de chong bia dat


def tokenize_vi(text: str):
    return re.findall(r"\w+", text.lower())


def call_gemini_retry(client, prompt: str, max_retries: int = 5):
    for attempt in range(1, max_retries + 1):
        try:
            res = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
            return res.text.strip()
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "quota" in err_str.lower():
                wait_sec = 20 * attempt
                print(f"      [Dinh gioi han API] Cho {wait_sec}s roi thu lai (lan {attempt}/{max_retries})...")
                time.sleep(wait_sec)
            elif "503" in err_str or "UNAVAILABLE" in err_str:
                time.sleep(10)
            else:
                return f"LOI API: {e}"
    return "LOI API: Het han muc (429)"


def build_prompt_c4(question: str, contexts: list[dict]):
    blocks = []
    for i, c in enumerate(contexts, 1):
        blocks.append(
            f"[Nguồn {i}]\n"
            f"- Mã tiêu chuẩn: {c['standard_code']} ({c['status']})\n"
            f"- Điều/Mục: {c['section']}\n"
            f"- Nội dung: {c['text']}"
        )
    ctx_str = "\n\n---\n\n".join(blocks)
    return f"""Bạn là trợ lý kỹ thuật chuyên ngành Thiết kế Cầu Đường tại Việt Nam.
Chỉ trả lời dựa trên NGUỒN TRÍCH DẪN bên dưới. Tuyệt đối không dùng kiến thức ngoài.

QUY TẮC BẮT BUỘC:
1. Trả lời thẳng vào số liệu/quy định kỹ thuật có trong nguồn.
2. BẮT BUỘC ghi rõ nguồn trích dẫn ngay sau câu trả lời theo đúng mẫu: (Nguồn: [Mã tiêu chuẩn], [Điều/Mục]).
3. Nếu nguồn là 22TCN 272-05, bắt buộc ghi chú: "(Lưu ý: 22TCN 272-05 đã hết hiệu lực, được thay thế bởi TCVN 11823:2017)".
4. Nếu các nguồn bên dưới KHÔNG chứa thông tin trực tiếp trả lời câu hỏi, chỉ trả lời đúng 1 câu: "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu."

NGUỒN TRÍCH DẪN:
{ctx_str}

CÂU HỎI: {question}
"""


def judge_answer(client, question, ground_truth, expected_cit, category, answer):
    judge_prompt = f"""Bạn là giám khảo chấm điểm hệ thống RAG tra cứu tiêu chuẩn cầu đường.
Hãy chấm câu trả lời của AI so với đáp án chuẩn theo 3 tiêu chí (chỉ trả về JSON hợp lệ):
- correct (0 hoặc 1): 1 nếu đúng ý chính/số liệu (với câu Ngoai_pham_vi: 1 nếu AI từ chối trả lời đúng, 0 nếu bịa đặt).
- citation_ok (0 hoặc 1): 1 nếu trích dẫn đúng tiêu chuẩn/điều khoản hoặc từ chối hợp lệ với câu ngoài phạm vi.
- hallucination (0 hoặc 1): 1 nếu AI tự bịa số liệu/điều khoản không có thật, 0 nếu không bịa.

Loại câu hỏi: {category}
Câu hỏi: {question}
Đáp án chuẩn: {ground_truth}
Trích dẫn chuẩn: {expected_cit}
Câu trả lời của AI: {answer}

Chỉ xuất đúng 1 dòng JSON dạng: {{"correct": 1, "citation_ok": 1, "hallucination": 0}}
"""
    txt = call_gemini_retry(client, judge_prompt)
    match = re.search(r"\{.*\}", txt.replace("\n", " "))
    if match:
        try:
            return json.loads(match.group(0))
        except Exception:
            pass
    return {"correct": 0, "citation_ok": 0, "hallucination": 0}


def save_c4(rows):
    if not rows:
        return
    with DETAIL_C4_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def export_summary_4_configs(c4_rows):
    all_rows = []
    if DETAIL_123_CSV.exists():
        with DETAIL_123_CSV.open("r", encoding="utf-8-sig") as f:
            all_rows.extend(list(csv.DictReader(f)))
    all_rows.extend(c4_rows)

    configs = [
        "C1_Baseline_Fixed",
        "C2_Structure_Vector",
        "C3_Hybrid_BM25_Vector",
        "C4_Hybrid_Rerank_Threshold",
    ]
    stats = {c: {"correct": 0, "citation_ok": 0, "hallucination": 0, "total": 0, "err": 0} for c in configs}
    for r in all_rows:
        c = r["config"]
        if c not in stats:
            continue
        if "LOI API" in r["ai_answer"]:
            stats[c]["err"] += 1
        stats[c]["correct"] += int(r["correct"])
        stats[c]["citation_ok"] += int(r["citation_ok"])
        stats[c]["hallucination"] += int(r["hallucination"])
        stats[c]["total"] += 1

    summary_rows = []
    print("\n================ BANG SO SANH 4 CAU HINH RAG ================")
    for c in configs:
        s = stats[c]
        n = max(s["total"], 1)
        acc = round(100 * s["correct"] / n, 1)
        cit = round(100 * s["citation_ok"] / n, 1)
        hal = round(100 * s["hallucination"] / n, 1)
        summary_rows.append(
            {
                "Cau_hinh": c,
                "So_cau": n,
                "Ty_le_dung (%)": acc,
                "Trich_dan_chuan (%)": cit,
                "Ty_le_bia_dat (%)": hal,
            }
        )
        print(f"{c:28s} | Dung: {acc:5.1f}% | Trich dan: {cit:5.1f}% | Bia dat: {hal:5.1f}% | Con loi: {s['err']}")

    with SUMMARY_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)


def main():
    with EVAL_CSV.open("r", encoding="utf-8-sig") as f:
        questions = list(csv.DictReader(f))

    # Ho tro chay tiep (resume) neu bi gian doan
    done_map = {}
    if DETAIL_C4_CSV.exists():
        with DETAIL_C4_CSV.open("r", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if "LOI API" not in r["ai_answer"]:
                    done_map[r["id"]] = r

    print(f"Da hoan thanh truoc do: {len(done_map)}/{len(questions)} cau C4.")

    print("Dang tai Embedder, Reranker va Qdrant...")
    embedder = SentenceTransformer(EMBED_MODEL)
    reranker = CrossEncoder(RERANK_MODEL)
    gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    qdrant_struct = QdrantClient(path="data/qdrant_db")

    struct_chunks = json.loads(STRUCT_JSON.read_text(encoding="utf-8"))
    bm25 = BM25Okapi([tokenize_vi(c["text"]) for c in struct_chunks])

    def retrieve_and_rerank(q_text):
        q_vec = embedder.encode(f"query: {q_text}", normalize_embeddings=True).tolist()
        vec_pts = qdrant_struct.query_points(collection_name="tcvn_chunks", query=q_vec, limit=TOP_K_RETRIEVE).points
        scores = bm25.get_scores(tokenize_vi(q_text))
        bm25_top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:TOP_K_RETRIEVE]

        rrf, id_to_ch = {}, {}
        for rank, pt in enumerate(vec_pts, 1):
            cid = pt.payload["chunk_id"]
            rrf[cid] = rrf.get(cid, 0.0) + 1.0 / (60 + rank)
            id_to_ch[cid] = pt.payload
        for rank, idx in enumerate(bm25_top, 1):
            ch = struct_chunks[idx]
            cid = ch["chunk_id"]
            rrf[cid] = rrf.get(cid, 0.0) + 1.0 / (60 + rank)
            id_to_ch[cid] = ch

        cand_ids = sorted(rrf, key=lambda k: rrf[k], reverse=True)[:TOP_K_RETRIEVE]
        candidates = [id_to_ch[cid] for cid in cand_ids]

        # Cham diem lai bang Cross-Encoder
        pairs = [(q_text, c["text"]) for c in candidates]
        ce_scores = reranker.predict(pairs)
        ranked = sorted(zip(ce_scores, candidates), key=lambda x: x[0], reverse=True)
        top_score = float(ranked[0][0]) if ranked else -99.0
        top_chunks = [c for s, c in ranked[:TOP_K_FINAL] if s >= RERANK_THRESHOLD]
        return top_chunks, top_score

    c4_rows = []
    processed_new = 0

    for i, q in enumerate(questions, 1):
        qid = q["id"]
        if qid in done_map:
            c4_rows.append(done_map[qid])
            continue

        q_text = q["question"]
        top_chunks, top_score = retrieve_and_rerank(q_text)
        print(f"[{i}/{len(questions)}] {qid} | Top Rerank Score: {top_score:.2f} | So doan qua nguong: {len(top_chunks)}")

        if not top_chunks or top_score < RERANK_THRESHOLD:
            ans = "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu (TCVN 11823:2017, TCVN 4054:2005, 22TCN 272-05)."
        else:
            prompt = build_prompt_c4(q_text, top_chunks)
            ans = call_gemini_retry(gemini, prompt)
            if "LOI API" in ans and ("429" in ans or "quota" in ans.lower() or "RESOURCE_EXHAUSTED" in ans):
                print("   -> Het han muc API. Da luu tien do C4, ban co the chay lai sau!")
                save_c4(c4_rows)
                export_summary_4_configs(c4_rows)
                return
            time.sleep(3.0)

        score = judge_answer(gemini, q_text, q["ground_truth"], q.get("expected_citation", ""), q["category"], ans)
        time.sleep(3.0)

        row = {
            "id": qid,
            "category": q["category"],
            "config": "C4_Hybrid_Rerank_Threshold",
            "question": q_text,
            "ground_truth": q["ground_truth"],
            "ai_answer": ans,
            "top_rerank_score": round(top_score, 3),
            "correct": score["correct"],
            "citation_ok": score["citation_ok"],
            "hallucination": score["hallucination"],
        }
        c4_rows.append(row)
        processed_new += 1

        if processed_new % 5 == 0:
            save_c4(c4_rows)

    save_c4(c4_rows)
    export_summary_4_configs(c4_rows)


if __name__ == "__main__":
    main()