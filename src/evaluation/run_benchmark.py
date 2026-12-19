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
OUT_DETAIL = pathlib.Path("data/eval_results_detail.csv")
OUT_SUMMARY = pathlib.Path("data/eval_summary.csv")

EMBED_MODEL = "intfloat/multilingual-e5-small"
GEMINI_MODEL = "gemini-3.5-flash-lite"
TOP_K = 5


def tokenize_vi(text: str):
    return re.findall(r"\w+", text.lower())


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
    try:
        res = client.models.generate_content(model=GEMINI_MODEL, contents=judge_prompt)
        match = re.search(r"\{.*\}", res.text.replace("\n", " "))
        if match:
            return json.loads(match.group(0))
    except Exception:
        pass
    return {"correct": 0, "citation_ok": 0, "hallucination": 0}


def main():
    print("1. Dang tai mo hinh va du lieu cho ca 3 cau hinh ...")
    embedder = SentenceTransformer(EMBED_MODEL)
    gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    qdrant_base = QdrantClient(path="data/qdrant_db_baseline")
    qdrant_struct = QdrantClient(path="data/qdrant_db")

    # Khoi tao BM25 cho Cau hinh 3 (Hybrid)
    struct_chunks = json.loads(STRUCT_JSON.read_text(encoding="utf-8"))
    bm25_corpus = [tokenize_vi(c["text"]) for c in struct_chunks]
    bm25 = BM25Okapi(bm25_corpus)

    with EVAL_CSV.open("r", encoding="utf-8-sig") as f:
        questions = list(csv.DictReader(f))

    def retrieve_baseline(q_vec):
        pts = qdrant_base.query_points(
            collection_name="tcvn_fixed", query=q_vec, limit=TOP_K
        ).points
        return [p.payload for p in pts]

    def retrieve_structure(q_vec):
        pts = qdrant_struct.query_points(
            collection_name="tcvn_chunks", query=q_vec, limit=TOP_K
        ).points
        return [p.payload for p in pts]

    def retrieve_hybrid(query_text, q_vec):
        # 1. Vector top 15
        vec_pts = qdrant_struct.query_points(
            collection_name="tcvn_chunks", query=q_vec, limit=15
        ).points
        # 2. BM25 top 15
        scores = bm25.get_scores(tokenize_vi(query_text))
        bm25_top_idx = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:15]

        # 3. Gop hang bang Reciprocal Rank Fusion (RRF)
        rrf_scores = {}
        id_to_chunk = {}
        for rank, pt in enumerate(vec_pts, 1):
            cid = pt.payload["chunk_id"]
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60 + rank)
            id_to_chunk[cid] = pt.payload
        for rank, idx in enumerate(bm25_top_idx, 1):
            ch = struct_chunks[idx]
            cid = ch["chunk_id"]
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (60 + rank)
            id_to_chunk[cid] = ch

        top_cids = sorted(rrf_scores, key=lambda k: rrf_scores[k], reverse=True)[:TOP_K]
        return [id_to_chunk[cid] for cid in top_cids]

    configs = [
        ("C1_Baseline_Fixed", lambda q, v: retrieve_baseline(v), False),
        ("C2_Structure_Vector", lambda q, v: retrieve_structure(v), True),
        ("C3_Hybrid_BM25_Vector", lambda q, v: retrieve_hybrid(q, v), True),
    ]

    detail_rows = []
    stats = {name: {"correct": 0, "citation_ok": 0, "hallucination": 0, "total": 0} for name, _, _ in configs}

    print(f"2. Bat dau chay thuc nghiem {len(questions)} cau hoi x 3 cau hinh ...")
    for row in questions:
        qid = row["id"]
        q_text = row["question"]
        q_vec = embedder.encode(f"query: {q_text}", normalize_embeddings=True).tolist()
        print(f"   Dang xu ly {qid}: {q_text[:60]}...")

        for cfg_name, ret_fn, strict in configs:
            ctxs = ret_fn(q_text, q_vec)
            prompt = build_prompt(q_text, ctxs, strict_mode=strict)
            try:
                ans = gemini.models.generate_content(model=GEMINI_MODEL, contents=prompt).text.strip()
            except Exception as e:
                ans = f"LOI API: {e}"
            time.sleep(1.5)

            score = judge_answer(
                gemini, q_text, row["ground_truth"], row["expected_citation"], row["category"], ans
            )
            time.sleep(1.5)

            stats[cfg_name]["correct"] += score["correct"]
            stats[cfg_name]["citation_ok"] += score["citation_ok"]
            stats[cfg_name]["hallucination"] += score["hallucination"]
            stats[cfg_name]["total"] += 1

            detail_rows.append(
                {
                    "id": qid,
                    "category": row["category"],
                    "config": cfg_name,
                    "question": q_text,
                    "ground_truth": row["ground_truth"],
                    "ai_answer": ans,
                    "correct": score["correct"],
                    "citation_ok": score["citation_ok"],
                    "hallucination": score["hallucination"],
                }
            )

    # Luu file chi tiet
    with OUT_DETAIL.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=detail_rows[0].keys())
        writer.writeheader()
        writer.writerows(detail_rows)

    # Luu bang tong hop va in ra Terminal
    summary_rows = []
    print("\n================ KET QUA SO SANH 3 CAU HINH ================")
    for cfg_name, s in stats.items():
        n = max(s["total"], 1)
        acc = round(100 * s["correct"] / n, 1)
        cit = round(100 * s["citation_ok"] / n, 1)
        hal = round(100 * s["hallucination"] / n, 1)
        summary_rows.append(
            {
                "Cau_hinh": cfg_name,
                "So_cau": n,
                "Ty_le_dung (%)": acc,
                "Trich_dan_chuan (%)": cit,
                "Ty_le_bia_dat (%)": hal,
            }
        )
        print(f"{cfg_name:24s} | Dung: {acc:5.1f}% | Trich dan: {cit:5.1f}% | Bia dat: {hal:5.1f}%")

    with OUT_SUMMARY.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)

    print(f"\nDa luu chi tiet tai: {OUT_DETAIL}")
    print(f"Da luu bang tong hop tai: {OUT_SUMMARY}")


if __name__ == "__main__":
    main()