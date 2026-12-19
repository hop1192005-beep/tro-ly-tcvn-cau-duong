import io
import base64
import pandas as pd
from openpyxl.styles import PatternFill, Font
import json
import math
import os
import pathlib
import re
import uuid
from datetime import datetime

import streamlit as st
from docx import Document
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

load_dotenv()

st.set_page_config(
    page_title="Trợ lý AI Tra cứu, Thẩm tra & Tính toán Tiêu chuẩn Cầu Đường",
    page_icon="🌉",
    layout="wide",
)
def apply_blueprint_theme():
    svg_bg = """<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
      <defs>
        <pattern id="grid-sm" width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#60a5fa" stroke-width="0.6" opacity="0.10"/>
        </pattern>
        <pattern id="grid-lg" width="120" height="120" patternUnits="userSpaceOnUse">
          <rect width="120" height="120" fill="url(#grid-sm)"/>
          <path d="M 120 0 L 0 0 0 120" fill="none" stroke="#60a5fa" stroke-width="1.0" opacity="0.18"/>
        </pattern>
      </defs>

      <rect width="1600" height="900" fill="url(#grid-lg)"/>

      <g stroke="#93c5fd" fill="none" opacity="0.22" stroke-linecap="round">
        <path d="M 880 355 Q 1240 315 1620 275" stroke-width="2.6"/>
        <path d="M 880 364 Q 1240 324 1620 284" stroke-width="1.2"/>
        <path d="M 1255 320 L 1285 110 L 1300 110 L 1330 312" stroke-width="2.2"/>
        <line x1="1272" y1="190" x2="1312" y2="190" stroke-width="1.6"/>
        <line x1="1264" y1="255" x2="1320" y2="255" stroke-width="1.6"/>
        <path d="M 1272 320 L 1272 410 M 1312 315 L 1312 410" stroke-width="1.8"/>
        <path d="M 1285 125 L 1010 342 M 1284 142 L 1060 337 M 1283 159 L 1110 332 M 1282 176 L 1160 327 M 1281 193 L 1205 323" stroke-width="1.0"/>
        <path d="M 1300 125 L 1540 285 M 1301 142 L 1495 290 M 1302 159 L 1450 295 M 1303 176 L 1405 300 M 1304 193 L 1365 305" stroke-width="1.0"/>
        <path d="M 1465 294 L 1485 145 L 1496 145 L 1516 289" stroke-width="1.8"/>
        <path d="M 1485 158 L 1350 307 M 1484 176 L 1390 302 M 1483 194 L 1430 298" stroke-width="0.9"/>
        <path d="M 1496 158 L 1605 277 M 1497 176 L 1575 280 M 1498 194 L 1545 284" stroke-width="0.9"/>
      </g>

      <g stroke="#93c5fd" fill="none" opacity="0.20" stroke-linecap="round">
        <path d="M -20 715 Q 340 695 760 760" stroke-width="2.6"/>
        <path d="M -20 724 Q 340 704 760 769" stroke-width="1.2"/>
        <path d="M 215 705 L 240 505 L 254 505 L 279 705" stroke-width="2.2"/>
        <line x1="229" y1="585" x2="265" y2="585" stroke-width="1.5"/>
        <line x1="222" y1="645" x2="272" y2="645" stroke-width="1.5"/>
        <path d="M 230 705 L 230 835 M 264 705 L 264 835" stroke-width="1.8"/>
        <path d="M 240 520 L 20 714 M 239 538 L 65 711 M 238 556 L 110 709 M 237 574 L 155 707 M 236 592 L 195 706" stroke-width="1.0"/>
        <path d="M 254 520 L 490 723 M 255 538 L 445 719 M 256 556 L 400 715 M 257 574 L 355 711 M 258 592 L 315 708" stroke-width="1.0"/>
        <path d="M 485 723 L 503 575 L 513 575 L 531 728" stroke-width="1.8"/>
        <path d="M 503 588 L 360 712 M 502 606 L 405 716 M 501 624 L 448 720" stroke-width="0.9"/>
        <path d="M 513 588 L 675 748 M 514 606 L 635 742 M 515 624 L 590 736" stroke-width="0.9"/>
        <path d="M -20 820 Q 120 780 260 830 T 560 855 T 820 910" stroke-width="1.0" stroke-dasharray="6 5"/>
        <path d="M -20 855 Q 150 820 310 865 T 640 895" stroke-width="0.9"/>
      </g>

      <g stroke="#93c5fd" opacity="0.22" stroke-width="1.2">
        <line x1="1380" y1="670" x2="1380" y2="820"/>
        <line x1="1305" y1="745" x2="1455" y2="745"/>
        <circle cx="1380" cy="745" r="18" fill="none"/>
      </g>
    </svg>"""

    b64_svg = base64.b64encode(svg_bg.encode("utf-8")).decode("utf-8")

    css = """
    <style>
    [data-testid="stAppViewContainer"] {
        background-color: #0B1628;
        background-image:
            radial-gradient(circle at 75% 20%, rgba(30, 64, 115, 0.35), transparent 55%),
            radial-gradient(circle at 18% 82%, rgba(23, 55, 102, 0.30), transparent 50%),
            url("data:image/svg+xml;base64,__SVG_B64__");
        background-size: cover;
        background-attachment: fixed;
        background-position: center;
    }
    [data-testid="stHeader"] {
        background: rgba(11, 22, 40, 0.0) !important;
    }
    [data-testid="stSidebar"] {
        background-color: rgba(18, 32, 54, 0.96) !important;
        border-right: 1px solid rgba(148, 163, 184, 0.18);
    }
    div.stButton > button:not([kind="primary"]),
    div.stDownloadButton > button {
        background-color: rgba(20, 35, 58, 0.82) !important;
        color: #E2E8F0 !important;
        border: 1px solid rgba(125, 170, 220, 0.32) !important;
        border-radius: 8px !important;
    }
    div.stButton > button:not([kind="primary"]):hover,
    div.stDownloadButton > button:hover {
        border-color: #38BDF8 !important;
        background-color: rgba(30, 52, 84, 0.95) !important;
        color: #FFFFFF !important;
    }
    div.stButton > button[kind="primary"] {
        background-color: #E64956 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }
    .stTextArea textarea,
    .stTextInput input,
    [data-baseweb="select"] > div {
        background-color: rgba(18, 32, 54, 0.85) !important;
        border: 1px solid rgba(125, 170, 220, 0.30) !important;
        color: #F1F5F9 !important;
        border-radius: 8px !important;
    }
    button[data-baseweb="tab"] {
        color: #94A3B8 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #38BDF8 !important;
    }
    [data-baseweb="tab-highlight"] {
        background-color: #38BDF8 !important;
    }
    [data-testid="stChatMessage"],
    [data-testid="stExpander"] {
        background-color: rgba(16, 29, 50, 0.82) !important;
        border: 1px solid rgba(125, 170, 220, 0.20) !important;
        border-radius: 10px !important;
    }
    /* Ep toan bo chu, tieu de, nhan sang mau trang sang */
    [data-testid="stAppViewContainer"] h1,
    [data-testid="stAppViewContainer"] h2,
    [data-testid="stAppViewContainer"] h3,
    [data-testid="stAppViewContainer"] p,
    [data-testid="stAppViewContainer"] label,
    [data-testid="stAppViewContainer"] span,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #F1F5F9 !important;
    }

    /* Chinh khung Upload PDF va o Chat sang nen toi dong bo */
    [data-testid="stFileUploaderDropzone"],
    [data-testid="stChatInput"] > div {
        background-color: rgba(18, 32, 54, 0.90) !important;
        border: 1px solid rgba(125, 170, 220, 0.35) !important;
        color: #F1F5F9 !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #FFFFFF !important;
    }
    </style>
    """.replace("__SVG_B64__", b64_svg)

    st.markdown(css, unsafe_allow_html=True)

apply_blueprint_theme()
STRUCT_JSON = pathlib.Path("data/chunks_json/chunks_structure.json")
EMBED_MODEL = "intfloat/multilingual-e5-small"
GEMINI_MODEL = "gemini-3.5-flash-lite"


def tokenize_vi(text: str):
    return re.findall(r"\w+", text.lower())


@st.cache_resource
def load_resources():
    embedder = SentenceTransformer(EMBED_MODEL)
    gemini = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    qdrant_struct = QdrantClient(path="data/qdrant_db")
    qdrant_base = QdrantClient(path="data/qdrant_db_baseline")

    struct_chunks = json.loads(STRUCT_JSON.read_text(encoding="utf-8"))
    bm25_box = {"model": BM25Okapi([tokenize_vi(c["text"]) for c in struct_chunks])}
    return embedder, gemini, qdrant_struct, qdrant_base, struct_chunks, bm25_box


def export_to_docx(title: str, query_text: str, answer_text: str, sources: list[dict]) -> bytes:
    doc = Document()
    doc.add_heading(title, level=1)
    doc.add_paragraph(f"Thời gian thực hiện: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

    doc.add_heading("1. Nội dung đầu vào", level=2)
    for line in query_text.splitlines():
        if line.strip():
            doc.add_paragraph(line)

    doc.add_heading("2. Kết quả phân tích & tổng hợp từ AI", level=2)
    for line in answer_text.splitlines():
        if line.strip():
            doc.add_paragraph(line)

    if sources:
        doc.add_heading("3. Nguồn trích dẫn gốc", level=2)
        for i, s in enumerate(sources, 1):
            p = doc.add_paragraph()
            run = p.add_run(f"[{i}] {s['standard_code']} ({s['status']}) — Mục: {s['section']}\n")
            run.bold = True
            p.add_run(s["text"])

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def ingest_uploaded_pdf(uploaded_file, std_code: str, status: str, embedder, qdrant_struct, struct_chunks, bm25_box):
    reader = PdfReader(uploaded_file)
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    full_text = re.sub(r"\n{3,}", "\n\n", full_text).strip()
    if not full_text:
        return 0

    chunk_size, overlap = 1000, 150
    new_chunks = []
    start = 0
    idx = 1
    while start < len(full_text):
        end = min(start + chunk_size, len(full_text))
        piece = full_text[start:end].strip()
        if len(piece) > 80:
            new_chunks.append({
                "chunk_id": f"upload_{uuid.uuid4().hex[:10]}",
                "standard_code": std_code.strip(),
                "status": status,
                "section": f"Đoạn {idx} (Tải lên)",
                "text": piece,
            })
            idx += 1
        if end == len(full_text):
            break
        start += chunk_size - overlap

    if not new_chunks:
        return 0

    texts_to_embed = [f"passage: {c['text']}" for c in new_chunks]
    vectors = embedder.encode(texts_to_embed, normalize_embeddings=True).tolist()
    points = [
        PointStruct(id=str(uuid.uuid4()), vector=vec, payload=ch)
        for ch, vec in zip(new_chunks, vectors)
    ]
    qdrant_struct.upsert(collection_name="tcvn_chunks", points=points)

    struct_chunks.extend(new_chunks)
    STRUCT_JSON.write_text(json.dumps(struct_chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    bm25_box["model"] = BM25Okapi([tokenize_vi(c["text"]) for c in struct_chunks])
    return len(new_chunks)


def retrieve_contexts(
    query: str,
    config_name: str,
    top_k: int,
    embedder,
    qdrant_struct,
    qdrant_base,
    struct_chunks,
    bm25,
    std_filter: str | None = None,
):
    q_vec = embedder.encode(f"query: {query}", normalize_embeddings=True).tolist()

    if config_name == "C1: Baseline (Fixed-size)" and not std_filter:
        pts = qdrant_base.query_points(collection_name="tcvn_fixed", query=q_vec, limit=top_k).points
        return [p.payload for p in pts], False

    if config_name == "C2: Structure + Vector" and not std_filter:
        pts = qdrant_struct.query_points(collection_name="tcvn_chunks", query=q_vec, limit=top_k).points
        return [p.payload for p in pts], True

    fetch_limit = 40 if std_filter else 15
    vec_pts = qdrant_struct.query_points(collection_name="tcvn_chunks", query=q_vec, limit=fetch_limit).points
    scores = bm25.get_scores(tokenize_vi(query))

    if std_filter:
        valid_indices = [
            i for i, c in enumerate(struct_chunks)
            if std_filter.lower() in c.get("standard_code", "").lower()
        ]
        bm25_top = sorted(valid_indices, key=lambda i: scores[i], reverse=True)[:15]
        vec_pts = [
            pt for pt in vec_pts
            if std_filter.lower() in pt.payload.get("standard_code", "").lower()
        ][:15]
    else:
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

    top_cids = sorted(rrf, key=lambda k: rrf[k], reverse=True)[:top_k]
    return [id_to_ch[cid] for cid in top_cids], True


def retrieve_for_compliance(
    specs_text: str,
    std_filter: str | None,
    embedder,
    qdrant_struct,
    qdrant_base,
    struct_chunks,
    bm25,
) -> list[dict]:
    lines = [ln.strip(" -•*\t") for ln in specs_text.splitlines() if ln.strip()]
    if not lines:
        return []

    header_ctx = lines[0]
    seen_ids = set()
    merged_ctxs = []

    for ln in lines[:10]:
        sub_q = f"{header_ctx} {ln}" if ln != header_ctx else ln
        ctxs, _ = retrieve_contexts(
            sub_q,
            "C3: Hybrid (BM25 + Vector)",
            3,
            embedder,
            qdrant_struct,
            qdrant_base,
            struct_chunks,
            bm25,
            std_filter=std_filter,
        )
        for c in ctxs:
            cid = c["chunk_id"]
            if cid not in seen_ids:
                seen_ids.add(cid)
                merged_ctxs.append(c)

    return merged_ctxs[:14]


def _safe_import(name, *args, **kwargs):
    if name == "math":
        return math
    raise ImportError(f"Không cho phép import thư viện: {name}")


def safe_exec_math(code_str: str) -> tuple[dict, str | None]:
    clean_code = re.sub(r"^```(?:python)?\s*|\s*```$", "", code_str.strip(), flags=re.MULTILINE).strip()
    forbidden = ["import os", "import sys", "subprocess", "open(", "exec(", "eval(", "shutil", "pathlib"]
    if any(bad in clean_code for bad in forbidden):
        return {}, "Mã tính toán chứa lệnh không được phép."

    safe_builtins = {
        "__import__": _safe_import,
        "round": round,
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "len": len,
        "pow": pow,
        "float": float,
        "int": int,
        "str": str,
    }
    safe_globals = {"__builtins__": safe_builtins, "math": math}
    local_vars = {}
    try:
        exec(clean_code, safe_globals, local_vars)
        return local_vars, None
    except Exception as e:
        return {}, f"Lỗi thực thi Python: {e}"


def rewrite_query_with_history(gemini, current_query: str, history: list[dict]) -> str:
    if not history:
        return current_query
    recent = history[-6:]
    conv_text = "\n".join(
        f"{'Người dùng' if m['role'] == 'user' else 'Trợ lý'}: {m['content'][:400]}"
        for m in recent
    )
    prompt = f"""Dựa vào lịch sử hội thoại về tiêu chuẩn thiết kế cầu đường dưới đây, hãy viết lại câu hỏi mới nhất thành MỘT câu hỏi độc lập, đầy đủ chủ ngữ và tên tiêu chuẩn (nếu câu mới đang hỏi nối tiếp).
Nếu câu hỏi mới đã đầy đủ ý hoặc chuyển sang chủ đề khác, giữ nguyên câu hỏi đó.
Chỉ trả về đúng 1 dòng câu hỏi đã viết lại, không giải thích thêm.

LỊCH SỬ:
{conv_text}

CÂU HỎI MỚI: {current_query}
CÂU HỎI ĐỘC LẬP:"""
    try:
        res = gemini.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        rewritten = res.text.strip().strip('"')
        return rewritten if rewritten else current_query
    except Exception:
        return current_query


def build_qa_prompt(question: str, contexts: list[dict], strict_mode: bool = True) -> str:
    blocks = []
    for i, c in enumerate(contexts, 1):
        blocks.append(
            f"[Nguồn {i}] Tiêu chuẩn: {c['standard_code']} ({c['status']}) | Mục: {c['section']}\n"
            f"Nội dung: {c['text']}"
        )
    ctx_str = "\n\n---\n\n".join(blocks)
    if not strict_mode:
        return f"Dựa vào tài liệu sau để trả lời câu hỏi kỹ thuật cầu đường.\n\nTÀI LIỆU:\n{ctx_str}\n\nCÂU HỎI: {question}"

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


def build_compare_prompt(topic: str, old_ctxs: list[dict], new_ctxs: list[dict]) -> str:
    old_str = "\n\n".join(
        f"[22TCN 272-05 | Mục: {c['section']}]\n{c['text']}" for c in old_ctxs
    ) or "Không tìm thấy đoạn trích dẫn phù hợp."
    new_str = "\n\n".join(
        f"[TCVN 11823:2017 | Mục: {c['section']}]\n{c['text']}" for c in new_ctxs
    ) or "Không tìm thấy đoạn trích dẫn phù hợp."

    return f"""Bạn là chuyên gia kỹ thuật Thiết kế Cầu Đường tại Việt Nam.
Hãy đối chiếu quy định giữa tiêu chuẩn cũ **22TCN 272-05** (đã hết hiệu lực) và tiêu chuẩn mới **TCVN 11823:2017** (hiện hành) cho hạng mục: "{topic}".

QUY TẮC BẮT BUỘC:
1. Chỉ sử dụng thông tin có trong các đoạn trích dẫn bên dưới, tuyệt đối không bịa đặt số liệu.
2. Trình bày kết quả dưới dạng **Bảng Markdown** gồm 4 cột: `Tiêu chí đối chiếu` | `22TCN 272-05 (Hết hiệu lực)` | `TCVN 11823:2017 (Hiện hành)` | `Nhận xét thay đổi`.
3. Ghi rõ số Mục/Điều khoản trong từng ô bảng. Nếu một trong hai tiêu chuẩn không có thông tin trong trích dẫn, ghi rõ "Chưa tìm thấy trong trích dẫn truy xuất".
4. Cuối cùng, thêm 1 mục ngắn **Khuyến nghị áp dụng thực tế** (2-3 dòng).

--- TRÍCH DẪN TỪ 22TCN 272-05 ---
{old_str}

--- TRÍCH DẪN TỪ TCVN 11823:2017 ---
{new_str}
"""


def build_compliance_prompt(specs_text: str, std_label: str, contexts: list[dict]) -> str:
    ctx_str = "\n\n---\n\n".join(
        f"[{c['standard_code']} | Mục: {c['section']}]\n{c['text']}" for c in contexts
    ) or "Không tìm thấy đoạn trích dẫn phù hợp."

    return f"""Bạn là Kỹ sư Chủ trì Thẩm tra Thiết kế Cầu Đường tại Việt Nam.
Hãy kiểm tra sự tuân thủ của các thông số thiết kế bên dưới so với tiêu chuẩn ({std_label}), DỰA HOÀN TOÀN vào các đoạn trích dẫn tiêu chuẩn được cung cấp.

QUY TẮC BẮT BUỘC:
1. Tuyệt đối KHÔNG tự bịa số liệu tiêu chuẩn nếu không có trong phần trích dẫn.
2. Trình bày kết quả bằng **Bảng Markdown** gồm 5 cột:
   `Hạng mục / Thông số` | `Giá trị thiết kế` | `Quy định tiêu chuẩn` | `Đánh giá` | `Trích dẫn & Kiến nghị`
3. Cột `Đánh giá` chỉ dùng đúng 1 trong 3 nhãn:
   - `✅ ĐẠT` (thỏa mãn quy định trong trích dẫn)
   - `❌ KHÔNG ĐẠT` (vi phạm giá trị tối thiểu/tối đa trong trích dẫn)
   - `⚠️ CẦN KIỂM TRA` (thiếu thông tin trong trích dẫn hoặc cần điều kiện bổ sung như trường hợp khó khăn/đặc biệt)
4. Sau bảng, viết mục **Tổng kết thẩm tra** ngắn gọn: đếm số hạng mục Đạt / Không đạt / Cần kiểm tra và nêu rõ các thông số bắt buộc phải điều chỉnh.

--- THÔNG SỐ THIẾT KẾ CẦN THẨM TRA ---
{specs_text}

--- TRÍCH DẪN TIÊU CHUẨN TRUY XUẤT ---
{ctx_str}
"""


def build_calc_prompt(problem_text: str, contexts: list[dict]) -> str:
    ctx_str = "\n\n---\n\n".join(
        f"[{c['standard_code']} ({c['status']}) | Mục: {c['section']}]\n{c['text']}" for c in contexts
    ) or "Không tìm thấy đoạn trích dẫn phù hợp."

    return f"""Bạn là Kỹ sư Tính toán Thiết kế Cầu Đường tại Việt Nam.
Nhiệm vụ của bạn là tra cứu công thức và hệ số trong các đoạn trích dẫn tiêu chuẩn dưới đây để giải bài toán kỹ thuật, đồng thời xuất ra mã Python sạch để máy tính thực thi chính xác con số cuối cùng.

QUY TẮC BẮT BUỘC:
1. Chỉ sử dụng công thức và hệ số tra bảng có trong phần TRÍCH DẪN TIÊU CHUẨN (nếu thiếu công thức trong trích dẫn, nêu rõ trong phần giải thích và không gán giá trị `ket_qua`).
2. Trả về đúng định dạng gồm 3 thẻ sau (không thêm văn bản ngoài 3 thẻ):

<FORMULA_LATEX>
Viết công thức toán học dưới dạng LaTeX chuẩn (ví dụ: R_{{min}} = \frac{{V^2}}{{127(\mu + i_{{sc}})}})
</FORMULA_LATEX>

<EXPLANATION>
- **Nguồn tiêu chuẩn áp dụng:** (Tên tiêu chuẩn, Mục/Điều khoản)
- **Thông số đầu vào & Tra bảng:** Liệt kê từng đại lượng, đơn vị và nguồn lấy số liệu.
- **Nhận xét kỹ thuật:** Lưu ý điều kiện áp dụng hoặc làm tròn theo tiêu chuẩn (nếu có).
</EXPLANATION>

<PYTHON_CODE>
# Chỉ dùng các phép toán cơ bản hoặc thư viện math
# Bắt buộc gán kết quả chính vào biến ket_qua (chuỗi có kèm đơn vị) và diễn giải ngắn vào biến ket_luan (chuỗi)
ket_qua = "..."
ket_luan = "..."
</PYTHON_CODE>

--- BÀI TOÁN CẦN TÍNH TOÁN ---
{problem_text}

--- TRÍCH DẪN TIÊU CHUẨN ---
{ctx_str}
"""


# ================= GIAO DIỆN CHÍNH =================
st.title("🌉 Trợ lý AI Tra cứu, Thẩm tra & Tính toán Tiêu chuẩn Cầu Đường")
st.caption("Hệ thống RAG đa tiêu chuẩn: TCVN 11823:2017 • TCVN 4054:2005 • 22TCN 272-05 & Mở rộng PDF")

embedder, gemini, qdrant_struct, qdrant_base, struct_chunks, bm25_box = load_resources()

with st.sidebar:
    st.header("⚙️ Cấu hình Hệ thống")
    config_name = st.selectbox(
        "Cấu hình truy xuất (RAG)",
        [
            "C3: Hybrid (BM25 + Vector)",
            "C2: Structure + Vector",
            "C1: Baseline (Fixed-size)",
        ],
        index=0,
    )
    top_k = st.slider("Số đoạn trích dẫn (Top-K)", min_value=3, max_value=8, value=5)
    enable_memory = st.toggle("Nhớ ngữ cảnh hội thoại (Multi-turn)", value=True)
    if st.button("🗑️ Xóa lịch sử trò chuyện", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("📥 Nạp thêm PDF Tiêu chuẩn")
    uploaded_pdf = st.file_uploader("Chọn file PDF (.pdf)", type=["pdf"])
    new_std_code = st.text_input("Mã tiêu chuẩn", placeholder="VD: TCVN 5729:2012")
    new_std_status = st.selectbox("Trạng thái hiệu lực", ["Hiện hành", "Hết hiệu lực"])
    if st.button("🚀 Nạp vào kho dữ liệu", use_container_width=True):
        if not uploaded_pdf or not new_std_code.strip():
            st.warning("Vui lòng chọn file PDF và nhập mã tiêu chuẩn.")
        else:
            with st.spinner("Đang đọc PDF, cắt đoạn và lập chỉ mục Qdrant..."):
                added = ingest_uploaded_pdf(
                    uploaded_pdf, new_std_code, new_std_status,
                    embedder, qdrant_struct, struct_chunks, bm25_box,
                )
            if added > 0:
                st.success(f"Đã nạp thành công {added} đoạn từ {new_std_code}!")
            else:
                st.error("Không trích xuất được chữ từ PDF (có thể là file scan ảnh).")

    st.divider()
    existing_stds = sorted({c["standard_code"] for c in struct_chunks})
    st.markdown("**Kho tiêu chuẩn hiện có:**\n" + "\n".join(f"- `{s}`" for s in existing_stds))

# Bảng tra nhanh giới hạn TCVN 4054:2005 theo tốc độ thiết kế V_tk (km/h)
TCVN_4054_LIMITS = {
    20:  {"R_min": 15,  "i_max": 11.0, "isc_max": 8.0},
    30:  {"R_min": 30,  "i_max": 9.0,  "isc_max": 8.0},
    40:  {"R_min": 60,  "i_max": 8.0,  "isc_max": 8.0},
    60:  {"R_min": 125, "i_max": 7.0,  "isc_max": 8.0},
    80:  {"R_min": 250, "i_max": 6.0,  "isc_max": 8.0},
    100: {"R_min": 400, "i_max": 5.0,  "isc_max": 8.0},
    120: {"R_min": 650, "i_max": 4.0,  "isc_max": 8.0},
}

def render_batch_excel_checker():
    st.markdown("---")
    st.subheader("📊 Thẩm tra hàng loạt từ file Excel (TCVN 4054:2005)")
    st.caption("Upload bảng yếu tố hình học tuyến (.xlsx hoặc .csv) để tự động quét lỗi vi phạm tiêu chuẩn và xuất báo cáo.")

    # 1. Nút tải file mẫu để test nhanh
    sample_df = pd.DataFrame([
        {"Cọc / Vị trí": "Km0+120 (Đỉnh P1)", "V_tk (km/h)": 60, "R_cong (m)": 150, "i_doc (%)": 5.5, "i_sc (%)": 6.0},
        {"Cọc / Vị trí": "Km0+450 (Đỉnh P2)", "V_tk (km/h)": 60, "R_cong (m)": 100, "i_doc (%)": 6.0, "i_sc (%)": 7.0},
        {"Cọc / Vị trí": "Km1+080 (Đỉnh P3)", "V_tk (km/h)": 80, "R_cong (m)": 280, "i_doc (%)": 6.8, "i_sc (%)": 8.5},
        {"Cọc / Vị trí": "Km1+600 (Đỉnh P4)", "V_tk (km/h)": 80, "R_cong (m)": 300, "i_doc (%)": 4.5, "i_sc (%)": 5.0},
    ])
    sample_buf = io.BytesIO()
    sample_df.to_excel(sample_buf, index=False, engine="openpyxl")
    st.download_button(
        label="📥 Tải file Excel mẫu để chạy thử",
        data=sample_buf.getvalue(),
        file_name="Mau_Thong_So_Tuyen_TCVN4054.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    # 2. Upload file Excel / CSV
    uploaded_excel = st.file_uploader(
        "Chọn file bảng thông số thiết kế (.xlsx, .csv)",
        type=["xlsx", "csv"],
        key="batch_excel_uploader",
    )

    if uploaded_excel is not None:
        df = pd.read_csv(uploaded_excel) if uploaded_excel.name.endswith(".csv") else pd.read_excel(uploaded_excel)
        st.write("**Dữ liệu đầu vào:**", df)

        if st.button("🚀 Chạy thẩm tra hàng loạt", type="primary", key="btn_run_batch"):
            ket_qua_list = []
            chi_tiet_list = []

            for _, row in df.iterrows():
                v = int(row.get("V_tk (km/h)", 60))
                r = float(row.get("R_cong (m)", 0))
                i_doc = float(row.get("i_doc (%)", 0))
                i_sc = float(row.get("i_sc (%)", 0))

                limit = TCVN_4054_LIMITS.get(v)
                if not limit:
                    ket_qua_list.append("CẢNH BÁO")
                    chi_tiet_list.append(f"V_tk={v} km/h không có trong bảng chuẩn TCVN 4054:2005")
                    continue

                errors = []
                if r < limit["R_min"]:
                    errors.append(f"R={r}m < R_min={limit['R_min']}m (Bảng 10)")
                if i_doc > limit["i_max"]:
                    errors.append(f"i_dọc={i_doc}% > i_max={limit['i_max']}% (Bảng 15)")
                if i_sc > limit["isc_max"]:
                    errors.append(f"i_sc={i_sc}% > i_sc_max={limit['isc_max']}% (Điều 5.4.3)")

                if errors:
                    ket_qua_list.append("KHÔNG ĐẠT")
                    chi_tiet_list.append("; ".join(errors))
                else:
                    ket_qua_list.append("ĐẠT")
                    chi_tiet_list.append("Đảm bảo yêu cầu TCVN 4054:2005")

            res_df = df.copy()
            res_df["Kết luận"] = ket_qua_list
            res_df["Chi tiết thẩm tra (TCVN 4054:2005)"] = chi_tiet_list

            # Thống kê nhanh
            tong = len(res_df)
            so_dat = (res_df["Kết luận"] == "ĐẠT").sum()
            so_loi = (res_df["Kết luận"] == "KHÔNG ĐẠT").sum()
            c1, c2, c3 = st.columns(3)
            c1.metric("Tổng số vị trí", tong)
            c2.metric("✅ Đạt tiêu chuẩn", so_dat)
            c3.metric("❌ Không đạt", so_loi)

            # Tô màu hiển thị trên web
            def highlight_status(row):
                if row["Kết luận"] == "KHÔNG ĐẠT":
                    return ["background-color: rgba(230, 73, 86, 0.30); color: #FFFFFF"] * len(row)
                elif row["Kết luận"] == "ĐẠT":
                    return ["background-color: rgba(34, 197, 94, 0.22); color: #FFFFFF"] * len(row)
                return [""] * len(row)

            st.dataframe(res_df.style.apply(highlight_status, axis=1), use_container_width=True)

            # Xuất file Excel có tô màu sẵn
            out_buf = io.BytesIO()
            with pd.ExcelWriter(out_buf, engine="openpyxl") as writer:
                res_df.to_excel(writer, index=False, sheet_name="Ket_Qua_Tham_Tra")
                ws = writer.sheets["Ket_Qua_Tham_Tra"]
                red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                bold_font = Font(bold=True)

                for cell in ws[1]:
                    cell.font = bold_font

                status_col_idx = res_df.columns.get_loc("Kết luận") + 1
                for row_idx in range(2, len(res_df) + 2):
                    val = ws.cell(row=row_idx, column=status_col_idx).value
                    fill = red_fill if val == "KHÔNG ĐẠT" else (green_fill if val == "ĐẠT" else None)
                    if fill:
                        for col_idx in range(1, len(res_df.columns) + 1):
                            ws.cell(row=row_idx, column=col_idx).fill = fill

            st.download_button(
                label="📥 Tải Báo cáo Thẩm tra (.xlsx)",
                data=out_buf.getvalue(),
                file_name="Bao_Cao_Tham_Tra_Hang_Loat.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
def render_vision_analyzer(gemini_client):
    from google.genai import types

    st.markdown("---")
    st.subheader("📷 Đọc ảnh Bản vẽ / Bảng số liệu (Multimodal Vision)")
    st.caption("Tải lên ảnh chụp mặt cắt ngang, bình đồ, bảng thông số hoặc đề bài thiết kế để AI tự động bóc tách số liệu và thẩm tra theo TCVN.")

    uploaded_img = st.file_uploader(
        "Chọn ảnh bản vẽ / bảng số liệu (.png, .jpg, .jpeg)",
        type=["png", "jpg", "jpeg", "webp"],
        key="vision_img_uploader",
    )

    if uploaded_img is not None:
        st.image(uploaded_img, caption="Ảnh đã tải lên", use_container_width=True)

        mode = st.radio(
            "Chọn chế độ phân tích:",
            [
                "🔍 Bóc tách thông số & Thẩm tra theo TCVN",
                "🧮 Bóc tách đề bài & Giải chi tiết",
            ],
            horizontal=True,
            key="vision_mode",
        )

        extra_note = st.text_input(
            "Yêu cầu bổ sung (tùy chọn):",
            placeholder="VD: Kiểm tra theo TCVN 4054:2005 đường cấp IV miền núi...",
            key="vision_extra_note",
        )

        if st.button("🚀 Phân tích ảnh bằng AI", type="primary", key="btn_run_vision"):
            with st.spinner("Đang đọc bản vẽ và đối chiếu tiêu chuẩn..."):
                if "Thẩm tra" in mode:
                    prompt = (
                        "Bạn là kỹ sư cầu đường cao cấp. Hãy đọc kỹ hình ảnh bản vẽ/bảng số liệu này và thực hiện:\n"
                        "1. Bóc tách toàn bộ thông số kỹ thuật nhìn thấy (cấp đường, V_tk, B_n, B_m, độ dốc, bán kính cong, kích thước kết cấu...) ra dạng bảng Markdown.\n"
                        "2. Đối chiếu các thông số đó với tiêu chuẩn cầu đường Việt Nam hiện hành (TCVN 4054:2005, TCVN 11823:2017).\n"
                        "3. Chỉ rõ hạng mục nào ĐẠT, hạng mục nào KHÔNG ĐẠT hoặc CẦN LƯU Ý kèm trích dẫn điều khoản.\n"
                    )
                else:
                    prompt = (
                        "Bạn là kỹ sư cầu đường. Hãy đọc kỹ hình ảnh đề bài/bảng số liệu này:\n"
                        "1. Tóm tắt lại chính xác toàn bộ dữ liệu đầu vào.\n"
                        "2. Nêu công thức tiêu chuẩn áp dụng (viết bằng LaTeX).\n"
                        "3. Tính toán từng bước chi tiết và đưa ra kết luận cuối cùng.\n"
                    )

                if extra_note.strip():
                    prompt += f"\nYêu cầu bổ sung từ người dùng: {extra_note.strip()}"

                img_part = types.Part.from_bytes(
                    data=uploaded_img.getvalue(),
                    mime_type=uploaded_img.type or "image/png",
                )
                resp = gemini_client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=[prompt, img_part],
                )
                st.markdown("### 📋 Kết quả phân tích từ ảnh")
                st.markdown(resp.text)
def export_calc_memo_docx(de_bai: str, ket_qua: str, sources: list = None) -> bytes:
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from datetime import datetime

    doc = Document()

    # Cài đặt font mặc định Times New Roman (chuẩn hồ sơ kỹ thuật VN)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    # Tiêu đề
    title = doc.add_heading("THUYẾT MINH TÍNH TOÁN THIẾT KẾ CẦU ĐƯỜNG", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph(f"Ngày lập: {datetime.now().strftime('%d/%m/%Y %H:%M')}  |  Hệ thống Trợ lý AI Tiêu chuẩn Cầu Đường")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Mục 1
    doc.add_heading("1. Yêu cầu tính toán & Thông số đầu vào", level=1)
    doc.add_paragraph(de_bai.strip())

    # Mục 2
    doc.add_heading("2. Cơ sở tiêu chuẩn áp dụng", level=1)
    if sources:
        for i, s in enumerate(sources, 1):
            code = s.get("standard_code", "TCVN")
            status = s.get("status", "")
            sec = s.get("section", "")
            doc.add_paragraph(f"[{i}] {code} ({status}) - Mục: {sec}", style="List Bullet")
    else:
        doc.add_paragraph("Áp dụng theo TCVN 4054:2005 / TCVN 11823:2017 hiện hành.")

    # Mục 3
    doc.add_heading("3. Quá trình tính toán & Kết quả", level=1)
    for line in ket_qua.splitlines():
        clean_line = line.replace("**", "").replace("### ", "").replace("## ", "").strip()
        if clean_line:
            doc.add_paragraph(clean_line)

    # Khung chữ ký cuối trang
    doc.add_paragraph("")
    sig_table = doc.add_table(rows=2, cols=2)
    sig_table.cell(0, 0).text = "NGƯỜI KIỂM TRA"
    sig_table.cell(0, 1).text = "NGƯỜI LẬP THUYẾT MINH"
    sig_table.cell(1, 0).text = "\n\n(Ký, ghi rõ họ tên)"
    sig_table.cell(1, 1).text = "\n\n(Ký, ghi rõ họ tên)"
    for row in sig_table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
def render_linear_interpolator():
    st.markdown("---")
    st.subheader("📐 Tra bảng & Nội suy tuyến tính tự động")
    st.caption("Tự động tìm 2 mốc chặn trên/dưới và nội suy tuyến tính chính xác bằng Python, tránh sai số khi tra bảng tiêu chuẩn.")

    interp_mode = st.radio(
        "Chọn chế độ nội suy:",
        [
            "📋 Tra bảng TCVN 4054:2005 (theo V_tk)",
            "✏️ Nhập 2 mốc (x1, y1) và (x2, y2) bất kỳ",
        ],
        horizontal=True,
        key="interp_mode",
    )

    if "TCVN 4054" in interp_mode:
        tcvn_table = {
            "Bán kính đường cong nằm tối thiểu R_min (m)": {20: 15.0, 30: 30.0, 40: 60.0, 60: 125.0, 80: 250.0, 100: 400.0, 120: 650.0},
            "Tầm nhìn hãm xe một chiều S1 (m)": {20: 20.0, 30: 30.0, 40: 40.0, 60: 75.0, 80: 100.0, 100: 150.0, 120: 210.0},
            "Độ dốc dọc lớn nhất i_max (%)": {20: 11.0, 30: 9.0, 40: 8.0, 60: 7.0, 80: 6.0, 100: 5.0, 120: 4.0},
        }
        col_a, col_b = st.columns([2, 1])
        param_name = col_a.selectbox("Chọn thông số cần tra:", list(tcvn_table.keys()), key="interp_param")
        x_val = col_b.number_input("Nhập V_tk cần tra (km/h):", min_value=20.0, max_value=120.0, value=70.0, step=5.0, key="interp_v")

        data_map = tcvn_table[param_name]
        xs = sorted(data_map.keys())

        if x_val in data_map:
            y_res = data_map[x_val]
            st.success(f"✅ Giá trị có sẵn trong bảng tại **V_tk = {x_val:g} km/h**: **{y_res:g}**")
        else:
            x1 = max(k for k in xs if k < x_val)
            x2 = min(k for k in xs if k > x_val)
            y1, y2 = data_map[x1], data_map[x2]
            y_res = y1 + (x_val - x1) / (x2 - x1) * (y2 - y1)

            st.info(f"Hai mốc chặn gần nhất: **({x1}, {y1})** và **({x2}, {y2})**")
            st.latex(
                rf"y = {y1} + \frac{{{x_val:g} - {x1}}}{{{x2} - {x1}}} \times ({y2} - {y1}) = {y_res:.4f}"
            )
            st.success(f"✅ Kết quả nội suy **{param_name}** tại V_tk = {x_val:g} km/h: **{y_res:.2f}**")
    else:
        c1, c2, c3 = st.columns(3)
        x1 = c1.number_input("Mốc dưới x1:", value=60.0, key="ip_x1")
        y1 = c1.number_input("Giá trị y1:", value=125.0, key="ip_y1")
        x2 = c2.number_input("Mốc trên x2:", value=80.0, key="ip_x2")
        y2 = c2.number_input("Giá trị y2:", value=250.0, key="ip_y2")
        x_val = c3.number_input("Giá trị x cần nội suy:", value=70.0, key="ip_x")

        if x2 == x1:
            st.error("⚠️ x1 và x2 không được bằng nhau.")
        else:
            y_res = y1 + (x_val - x1) / (x2 - x1) * (y2 - y1)
            st.latex(
                rf"y = {y1:g} + \frac{{{x_val:g} - {x1:g}}}{{{x2:g} - {x1:g}}} \times ({y2:g} - {y1:g}) = {y_res:.4f}"
            )
            st.success(f"✅ Kết quả nội suy tại x = {x_val:g}: **y = {y_res:.4f}**")
tab_qa, tab_compare, tab_check, tab_calc = st.tabs([
    "💬 Tra cứu & Hỏi đáp",
    "⚖️ So sánh Cũ – Mới",
    "✅ Thẩm tra Thiết kế",
    "🧮 Tính toán Công thức",
])

# ----------------- TAB 1: HỎI ĐÁP MULTI-TURN -----------------
with tab_qa:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            if msg.get("rewritten"):
                st.caption(f"🔄 *Ngữ cảnh truy xuất:* {msg['rewritten']}")
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander(f"📚 Xem {len(msg['sources'])} nguồn trích dẫn"):
                    for i, s in enumerate(msg["sources"], 1):
                        st.markdown(f"**[{i}] {s['standard_code']}** ({s['status']}) — *Mục: {s['section']}*")
                        st.caption(s["text"][:450] + ("..." if len(s["text"]) > 450 else ""))
                docx_bytes = export_to_docx(
                    "PHIẾU TRA CỨU TIÊU CHUẨN CẦU ĐƯỜNG",
                    msg.get("question", ""),
                    msg["content"],
                    msg["sources"],
                )
                st.download_button(
                    label="📄 Tải phiếu tra cứu (.docx)",
                    data=docx_bytes,
                    file_name=f"phieu_tra_cuu_{idx}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key=f"dl_qa_{idx}",
                )

    if user_q := st.chat_input("Nhập câu hỏi tra cứu tiêu chuẩn cầu đường..."):
        with st.chat_message("user"):
            st.markdown(user_q)

        search_q = user_q
        rewritten_note = None
        if enable_memory and st.session_state.messages:
            search_q = rewrite_query_with_history(gemini, user_q, st.session_state.messages)
            if search_q.lower() != user_q.lower():
                rewritten_note = search_q

        with st.chat_message("assistant"):
            if rewritten_note:
                st.caption(f"🔄 *Ngữ cảnh truy xuất:* {rewritten_note}")
            with st.spinner("Đang truy xuất tiêu chuẩn và tổng hợp câu trả lời..."):
                ctxs, strict = retrieve_contexts(
                    search_q, config_name, top_k,
                    embedder, qdrant_struct, qdrant_base, struct_chunks, bm25_box["model"],
                )
                prompt = build_qa_prompt(search_q, ctxs, strict_mode=strict)
                try:
                    ans = gemini.models.generate_content(model=GEMINI_MODEL, contents=prompt).text.strip()
                except Exception as e:
                    ans = f"⚠️ Lỗi gọi API Gemini: {e}"

            st.markdown(ans)
            with st.expander(f"📚 Xem {len(ctxs)} nguồn trích dẫn"):
                for i, s in enumerate(ctxs, 1):
                    st.markdown(f"**[{i}] {s['standard_code']}** ({s['status']}) — *Mục: {s['section']}*")
                    st.caption(s["text"][:450] + ("..." if len(s["text"]) > 450 else ""))

            docx_bytes = export_to_docx(
                "PHIẾU TRA CỨU TIÊU CHUẨN CẦU ĐƯỜNG",
                search_q,
                ans,
                ctxs,
            )
            st.download_button(
                label="📄 Tải phiếu tra cứu (.docx)",
                data=docx_bytes,
                file_name=f"phieu_tra_cuu_{len(st.session_state.messages) + 1}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key=f"dl_qa_new_{len(st.session_state.messages)}",
            )

        st.session_state.messages.append({"role": "user", "content": user_q})
        st.session_state.messages.append({
            "role": "assistant",
            "question": search_q,
            "content": ans,
            "sources": ctxs,
            "rewritten": rewritten_note,
        })

# ----------------- TAB 2: SO SÁNH TIÊU CHUẨN CŨ - MỚI -----------------
with tab_compare:
    st.subheader("⚖️ Đối chiếu quy định giữa 22TCN 272-05 và TCVN 11823:2017")
    st.caption("Nhập một hạng mục kỹ thuật, hệ thống sẽ truy xuất song song từ cả hai bộ tiêu chuẩn và lập bảng so sánh.")

    suggestions = [
        "Tuổi thọ thiết kế công trình cầu",
        "Tải trọng xe thiết kế HL-93",
        "Hệ số sức kháng kết cấu bê tông",
        "Chiều cao lan can cầu",
    ]
    cols = st.columns(len(suggestions))
    for col, sug in zip(cols, suggestions):
        if col.button(sug, use_container_width=True):
            st.session_state.compare_topic = sug

    topic = st.text_input(
        "Hạng mục cần so sánh:",
        value=st.session_state.get("compare_topic", ""),
        placeholder="Ví dụ: tải trọng làn thiết kế, khoảng cách tối thiểu giữa các cọc, hệ số tải trọng...",
    )

    if st.button("🔍 So sánh ngay", type="primary") and topic.strip():
        with st.spinner("Đang truy xuất song song 22TCN 272-05 và TCVN 11823:2017..."):
            old_ctxs, _ = retrieve_contexts(
                topic, "C3: Hybrid (BM25 + Vector)", 4,
                embedder, qdrant_struct, qdrant_base, struct_chunks, bm25_box["model"],
                std_filter="272",
            )
            new_ctxs, _ = retrieve_contexts(
                topic, "C3: Hybrid (BM25 + Vector)", 4,
                embedder, qdrant_struct, qdrant_base, struct_chunks, bm25_box["model"],
                std_filter="11823",
            )
            cmp_prompt = build_compare_prompt(topic, old_ctxs, new_ctxs)
            try:
                cmp_ans = gemini.models.generate_content(model=GEMINI_MODEL, contents=cmp_prompt).text.strip()
            except Exception as e:
                cmp_ans = f"⚠️ Lỗi gọi API Gemini: {e}"

        st.session_state.last_compare = {
            "topic": topic,
            "ans": cmp_ans,
            "old_ctxs": old_ctxs,
            "new_ctxs": new_ctxs,
        }

    if "last_compare" in st.session_state:
        res = st.session_state.last_compare
        st.markdown(res["ans"])

        cmp_docx = export_to_docx(
            "BẢNG ĐỐI CHIẾU TIÊU CHUẨN 22TCN 272-05 VÀ TCVN 11823:2017",
            f"Hạng mục đối chiếu: {res['topic']}",
            res["ans"],
            res["old_ctxs"] + res["new_ctxs"],
        )
        st.download_button(
            label="📄 Tải bảng đối chiếu (.docx)",
            data=cmp_docx,
            file_name="doi_chieu_tieu_chuan.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

        c1, c2 = st.columns(2)
        with c1:
            with st.expander(f"📘 Nguồn 22TCN 272-05 ({len(res['old_ctxs'])} đoạn)"):
                for i, s in enumerate(res["old_ctxs"], 1):
                    st.markdown(f"**[{i}] Mục: {s['section']}**")
                    st.caption(s["text"][:450] + ("..." if len(s["text"]) > 450 else ""))
        with c2:
            with st.expander(f"📗 Nguồn TCVN 11823:2017 ({len(res['new_ctxs'])} đoạn)"):
                for i, s in enumerate(res["new_ctxs"], 1):
                    st.markdown(f"**[{i}] Mục: {s['section']}**")
                    st.caption(s["text"][:450] + ("..." if len(s["text"]) > 450 else ""))

# ----------------- TAB 3: THẨM TRA THIẾT KẾ TỰ ĐỘNG -----------------
with tab_check:
    st.subheader("✅ Thẩm tra Thông số Thiết kế Tự động (Compliance Checker)")
    st.caption("Nhập danh sách thông số kỹ thuật đồ án (mỗi thông số 1 dòng), hệ thống sẽ tự động truy xuất quy định tương ứng và lập bảng thẩm tra Đạt / Không đạt.")

    std_options = {
        "TCVN 4054:2005 (Đường ô tô)": "4054",
        "TCVN 11823:2017 (Cầu đường bộ)": "11823",
        "Tất cả tiêu chuẩn trong kho": None,
    }
    selected_std_label = st.selectbox("Chọn bộ tiêu chuẩn thẩm tra:", list(std_options.keys()))

    sample_road = (
        "Đường ô tô cấp III đồng bằng, vận tốc thiết kế Vtk = 80 km/h\n"
        "Bán kính đường cong nằm nhỏ nhất: R = 220 m\n"
        "Độ dốc dọc lớn nhất: i_max = 6%\n"
        "Bề rộng 1 làn xe chạy: 3.5 m\n"
        "Bề rộng lề đường: 2.0 m"
    )
    sample_bridge = (
        "Thiết kế cầu đường bộ mới theo TCVN 11823:2017\n"
        "Tuổi thọ thiết kế công trình cầu: 75 năm\n"
        "Hoạt tải xe thiết kế: HL-93\n"
        "Chiều cao lan can cầu cho người đi bộ: 1.0 m"
    )

    mc1, mc2 = st.columns(2)
    if mc1.button("🛣️ Nạp mẫu đồ án Đường (TCVN 4054)", use_container_width=True):
        st.session_state.compliance_input = sample_road
    if mc2.button("🌉 Nạp mẫu đồ án Cầu (TCVN 11823)", use_container_width=True):
        st.session_state.compliance_input = sample_bridge

    specs_input = st.text_area(
        "Danh sách thông số thiết kế cần thẩm tra (mỗi thông số 1 dòng):",
        value=st.session_state.get("compliance_input", ""),
        height=170,
        placeholder="Ví dụ:\nĐường cấp III đồng bằng, Vtk = 80 km/h\nBán kính đường cong nằm: 220 m\nĐộ dốc dọc lớn nhất: 6%",
    )

    if st.button("✅ Thẩm tra thiết kế ngay", type="primary") and specs_input.strip():
        with st.spinner("Đang tách thông số, truy xuất quy định tiêu chuẩn và lập biên bản thẩm tra..."):
            check_ctxs = retrieve_for_compliance(
                specs_input,
                std_options[selected_std_label],
                embedder,
                qdrant_struct,
                qdrant_base,
                struct_chunks,
                bm25_box["model"],
            )
            check_prompt = build_compliance_prompt(specs_input, selected_std_label, check_ctxs)
            try:
                check_ans = gemini.models.generate_content(model=GEMINI_MODEL, contents=check_prompt).text.strip()
            except Exception as e:
                check_ans = f"⚠️ Lỗi gọi API Gemini: {e}"

        st.session_state.last_compliance = {
            "specs": specs_input,
            "std": selected_std_label,
            "ans": check_ans,
            "ctxs": check_ctxs,
        }

    if "last_compliance" in st.session_state:
        cres = st.session_state.last_compliance
        st.markdown(cres["ans"])

        check_docx = export_to_docx(
            f"BIÊN BẢN THẨM TRA THIẾT KẾ ({cres['std']})",
            cres["specs"],
            cres["ans"],
            cres["ctxs"],
        )
        st.download_button(
            label="📄 Tải Biên bản Thẩm tra (.docx)",
            data=check_docx,
            file_name="bien_ban_tham_tra_thiet_ke.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

        with st.expander(f"📚 Xem {len(cres['ctxs'])} đoạn tiêu chuẩn đã đối chiếu"):
            for i, s in enumerate(cres["ctxs"], 1):
                st.markdown(f"**[{i}] {s['standard_code']}** ({s['status']}) — *Mục: {s['section']}*")
                st.caption(s["text"][:450] + ("..." if len(s["text"]) > 450 else ""))

# ----------------- TAB 4: TÍNH TOÁN CÔNG THỨC TIÊU CHUẨN -----------------
    render_vision_analyzer(gemini)
    render_batch_excel_checker()
with tab_calc:
    st.subheader("🧮 Trợ lý Tính toán Công thức Tiêu chuẩn (RAG + Python Calculator)")
    st.caption("Tra cứu công thức & hệ số từ tiêu chuẩn, tự động sinh mã Python thực thi phép tính để đảm bảo độ chính xác tuyệt đối.")

    calc_samples = [
        (
            "🛣️ Bán kính cong nằm tối thiểu (TCVN 4054)",
            "Tính bán kính đường cong nằm tối thiểu cho tuyến đường ô tô có vận tốc thiết kế V = 80 km/h, độ dốc siêu cao lớn nhất isc = 0.06, hệ số lực ngang mu = 0.12 theo công thức trong TCVN 4054:2005.",
        ),
        (
            "🛑 Tầm nhìn hãm xe một chiều (TCVN 4054)",
            "Tính chiều dài tầm nhìn hãm xe một chiều S1 cho đường ô tô có vận tốc thiết kế V = 60 km/h, độ dốc dọc xuống dốc i = -0.04, hệ số bám dọc phi = 0.35, thời gian phản ứng tâm lý lái xe t = 2.5 giây theo TCVN 4054:2005.",
        ),
        (
            "🌉 Hệ số xung kích IM & Tải trọng trục (TCVN 11823)",
            "Tra cứu hệ số tải trọng xung kích (IM) cho trạng thái giới hạn cường độ theo TCVN 11823:2017 và tính tổng tải trọng trục sau xe tải thiết kế 145 kN sau khi nhân hệ số xung kích và hệ số tải trọng hoạt tải gamma_LL = 1.75.",
        ),
    ]

    ccols = st.columns(len(calc_samples))
    for col, (label, prob) in zip(ccols, calc_samples):
        if col.button(label, use_container_width=True):
            st.session_state.calc_problem = prob

    problem_input = st.text_area(
        "Nhập đề bài / thông số cần tính toán theo tiêu chuẩn:",
        value=st.session_state.get("calc_problem", ""),
        height=120,
        placeholder="Ví dụ: Tính bán kính đường cong nằm tối thiểu với V = 80 km/h, isc = 0.06, mu = 0.12 theo TCVN 4054:2005...",
    )

    if st.button("⚙️ Tra công thức & Tính toán", type="primary") and problem_input.strip():
        with st.spinner("Đang truy xuất công thức tiêu chuẩn và thực thi phép tính Python..."):
            calc_ctxs, _ = retrieve_contexts(
                problem_input,
                "C3: Hybrid (BM25 + Vector)",
                5,
                embedder,
                qdrant_struct,
                qdrant_base,
                struct_chunks,
                bm25_box["model"],
            )
            calc_prompt = build_calc_prompt(problem_input, calc_ctxs)
            try:
                raw_resp = gemini.models.generate_content(model=GEMINI_MODEL, contents=calc_prompt).text.strip()

                m_latex = re.search(r"<FORMULA_LATEX>(.*?)</FORMULA_LATEX>", raw_resp, re.S)
                m_exp = re.search(r"<EXPLANATION>(.*?)</EXPLANATION>", raw_resp, re.S)
                m_code = re.search(r"<PYTHON_CODE>(.*?)</PYTHON_CODE>", raw_resp, re.S)

                latex_str = m_latex.group(1).strip() if m_latex else ""
                exp_str = m_exp.group(1).strip() if m_exp else raw_resp
                code_str = m_code.group(1).strip() if m_code else ""

                exec_vars, exec_err = safe_exec_math(code_str) if code_str else ({}, "Không sinh được mã tính toán.")

                st.session_state.last_calc = {
                    "problem": problem_input,
                    "latex": latex_str,
                    "explanation": exp_str,
                    "code": code_str,
                    "exec_vars": exec_vars,
                    "exec_err": exec_err,
                    "ctxs": calc_ctxs,
                }
            except Exception as e:
                st.error(f"⚠️ Lỗi gọi API Gemini: {e}")

    if "last_calc" in st.session_state:
        lcalc = st.session_state.last_calc

        if lcalc["latex"]:
            st.markdown("**📐 Công thức trích xuất từ tiêu chuẩn:**")
            st.latex(lcalc["latex"])

        st.markdown(lcalc["explanation"])

        if lcalc["exec_err"]:
            st.warning(f"⚠️ {lcalc['exec_err']}")
        else:
            ket_qua = lcalc["exec_vars"].get("ket_qua", "Đã tính xong")
            ket_luan = lcalc["exec_vars"].get("ket_luan", "")
            st.success(f"**🎯 Kết quả tính toán (Python):** `{ket_qua}`\n\n{ket_luan}")

        if lcalc["code"]:
            with st.expander("🐍 Xem mã nguồn Python đã thực thi"):
                st.code(lcalc["code"], language="python")

        with st.expander(f"📚 Xem {len(lcalc['ctxs'])} nguồn tiêu chuẩn đã tra cứu"):
            for i, s in enumerate(lcalc["ctxs"], 1):
                st.markdown(f"**[{i}] {s['standard_code']}** ({s['status']}) — *Mục: {s['section']}*")
                st.caption(s["text"][:450] + ("..." if len(s["text"]) > 450 else ""))

        report_body = (
            f"Công thức tiêu chuẩn (LaTeX): {lcalc['latex']}\n\n"
            f"{lcalc['explanation']}\n\n"
            f"Kết quả tính toán Python: {lcalc['exec_vars'].get('ket_qua', '')}\n"
            f"{lcalc['exec_vars'].get('ket_luan', '')}"
        )
        calc_docx = export_calc_memo_docx(
            de_bai=lcalc["problem"],
            ket_qua=report_body,
            sources=lcalc["ctxs"],
        )
        st.download_button(
            label="📄 Tải Thuyết minh Tính toán (.docx)",
            data=calc_docx,
            file_name="thuyet_minh_tinh_toan.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    render_linear_interpolator()