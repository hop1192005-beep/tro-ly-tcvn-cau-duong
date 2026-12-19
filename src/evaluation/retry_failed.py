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
from sentence_transformers import SentenceTransformer

load_dotenv()

EVAL_CSV = pathlib.Path("data/eval_questions.csv")
STRUCT_JSON = pathlib.Path("data/chunks_json/chunks_structure.json")
DETAIL_CSV = pathlib.Path("data/eval_results_detail.csv")
SUMMARY_CSV = pathlib.Path("data/eval_summary.csv")

EMBED_MODEL = "intfloat/multilingual-e5-small"
GEMINI_MODEL = "gemini-3.5-flash-lite"
TOP_K = 5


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
            else:
                return f"LOI API: {e}"
    return "LOI API: Het han muc (429)"


def build_prompt(question: str, contexts: list[dict], strict_mode: bool = True):
    blocks = []
    for i, c in enumerate(contexts, 1):
        blocks.append(
            f"[Nguồn {i}] Tiêu chuẩn: {c['standard_code']} ({c['status']}) | Mục: {c['section']}\n"
            f"Nội dung: {c['text']}"
        )
    ctx_str = "\n\n---\n\n".join(blocks)
    if not strict_mode:
        return (
            f"Dựa vào tài liệu sau để trả lời câu hỏi kỹ thuật cầu đường.\n\n"
            f"TÀI LIỆU:\n{ctx_str}\n\nCÂU HỎI: {question}"
        )
    return f"""Bạn là trợ lý kỹ thuật chuyên ngành Thiết kế Cầu Đường tại Việt Nam.
Trả lời câu hỏi dựa HOÀN TOÀN vào các đoạn trích dẫn bên dưới.

QUY TẮC BẮT BUỘC:
1. Trả lời ngắn gọn, chính xác theo số liệu/quy định trong tài liệu.
2. Luôn trích dẫn nguồn theo định dạng: (Tên tiêu chuẩn, Mục/Điều khoản).
3. Nếu thông tin từ 22TCN 272-05, bắt buộc ghi chú tiêu chuẩn này đã hết hiệu lực (thay thế bởi TCVN 11823:2017).
4. Nếu tài liệu KHÔNG có thông tin trả lời, nói thẳng: "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu", tuyệt đối không bịa đặt.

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


def save_results(rows):
    with DETAIL_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def export_summary(rows):
    configs = ["C1_Baseline_Fixed", "C2_Structure_Vector", "C3_Hybrid_BM25_Vector"]
    stats = {c: {"correct": 0, "citation_ok": 0, "hallucination": 0, "total": 0, "err": 0} for c in configs}
    for r in rows:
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
    print("\n================ KET QUA CAP NHAT 3 CAU HINH ================")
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
        print(f"{c:24s} | Dung: {acc:5.1f}% | Trich dan: {cit:5.1f}% | Bia dat: {hal:5.1f}% | Con loi: {s['err']}")

    with SUMMARY_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)


def main():
    with EVAL_CSV.open("r", encoding="utf-8-sig") as f:
        q_map = {r["id"]: r for r in csv.DictReader(f)}

    with DETAIL_CSV.open("r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    failed_indices = [i for i, r in enumerate(rows) if "LOI API" in r["ai_answer"]]
    print(f"Tim thay {len(failed_indices)} dong LOI API can chay bu.")
    if not failed_indices:
        export_summary(rows)
        return

    embedder = SentenceTransformer(EMBED_MODEL)
    gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    qdrant_base = QdrantClient(path="data/qdrant_db_baseline")
    qdrant_struct = QdrantClient(path="data/qdrant_db")

    struct_chunks = json.loads(STRUCT_JSON.read_text(encoding="utf-8"))
    bm25 = BM25Okapi([tokenize_vi(c["text"]) for c in struct_chunks])

    vec_cache = {}

    def get_vec(q_text):
        if q_text not in vec_cache:
            vec_cache[q_text] = embedder.encode(f"query: {q_text}", normalize_embeddings=True).tolist()
        return vec_cache[q_text]

    def retrieve(cfg_name, q_text):
        q_vec = get_vec(q_text)
        if cfg_name == "C1_Baseline_Fixed":
            pts = qdrant_base.query_points(collection_name="tcvn_fixed", query=q_vec, limit=TOP_K).points
            return [p.payload for p in pts], False
        if cfg_name == "C2_Structure_Vector":
            pts = qdrant_struct.query_points(collection_name="tcvn_chunks", query=q_vec, limit=TOP_K).points
            return [p.payload for p in pts], True

        vec_pts = qdrant_struct.query_points(collection_name="tcvn_chunks", query=q_vec, limit=15).points
        scores = bm25.get_scores(tokenize_vi(q_text))
        bm25_top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:15]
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
        top_cids = sorted(rrf, key=lambda k: rrf[k], reverse=True)[:TOP_K]
        return [id_to_ch[cid] for cid in top_cids], True

    fixed_count = 0
    for count, idx in enumerate(failed_indices, 1):
        r = rows[idx]
        qid, cfg = r["id"], r["config"]
        q_text = r["question"]
        print(f"[{count}/{len(failed_indices)}] Chay bu {qid} ({cfg})...")

        ctxs, strict = retrieve(cfg, q_text)
        prompt = build_prompt(q_text, ctxs, strict_mode=strict)
        ans = call_gemini_retry(gemini, prompt)
        if "LOI API" in ans:
            print("   ->", ans)
            if "429" in ans or "quota" in ans.lower() or "RESOURCE_EXHAUSTED" in ans:
                print("   -> Het han muc API. Da luu tien do, ban co the chay lai sau!")
                save_results(rows)
                export_summary(rows)
                return
            continue
        time.sleep(3.5)
        exp_cit = q_map.get(qid, {}).get("expected_citation", "")
        score = judge_answer(gemini, q_text, r["ground_truth"], exp_cit, r["category"], ans)
        time.sleep(3.5)

        r["ai_answer"] = ans
        r["correct"] = score["correct"]
        r["citation_ok"] = score["citation_ok"]
        r["hallucination"] = score["hallucination"]
        fixed_count += 1

        if fixed_count % 5 == 0:
            save_results(rows)

    save_results(rows)
    export_summary(rows)


if __name__ == "__main__":
    main()