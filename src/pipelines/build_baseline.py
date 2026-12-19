import json
import pathlib
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

MD_DIR = pathlib.Path("data/markdown_clean")
OUT_JSON = pathlib.Path("data/chunks_json/chunks_fixed.json")
QDRANT_BASELINE_PATH = "data/qdrant_db_baseline"
COLLECTION_NAME = "tcvn_fixed"
MODEL_NAME = "intfloat/multilingual-e5-small"

STANDARDS_META = {
    "TCVN_11823_2017": ("TCVN 11823:2017", "Đang hiệu lực (thay thế 22TCN 272-05)"),
    "TCVN4054_2005": ("TCVN 4054:2005", "Đang hiệu lực"),
    "22TCN_272_05": ("22TCN 272-05", "Hết hiệu lực (được thay thế bởi TCVN 11823:2017)"),
}


def fixed_size_chunk(text: str, chunk_size: int = 1000, overlap: int = 150):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        part = text[start:end].strip()
        if len(part) >= 40:
            chunks.append(part)
        if end >= len(text):
            break
        start += chunk_size - overlap
    return chunks


def main():
    print("1. Dang cat van ban theo do dai co dinh (Baseline Fixed-size) ...")
    all_chunks = []
    for md_path in sorted(MD_DIR.glob("*.md")):
        std_code, status = STANDARDS_META.get(md_path.stem, (md_path.stem, "Không rõ"))
        text = md_path.read_text(encoding="utf-8")
        parts = fixed_size_chunk(text)
        for i, p in enumerate(parts, 1):
            all_chunks.append(
                {
                    "chunk_id": f"fixed_{md_path.stem}_{i:05d}",
                    "standard_code": std_code,
                    "status": status,
                    "section": "Fixed-size (không tách điều khoản)",
                    "text": p,
                }
            )
        print(f"   [{std_code}] -> {len(parts)} chunks")

    OUT_JSON.write_text(
        json.dumps(all_chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"   -> Tong cong: {len(all_chunks)} chunks. Da luu tai {OUT_JSON}")

    print(f"2. Dang tai mo hinh embedding ({MODEL_NAME}) ...")
    model = SentenceTransformer(MODEL_NAME)

    print("3. Dang ma hoa vector cho Baseline (mat khoang 8-10 phut tren CPU) ...")
    texts = [f"passage: {c['text']}" for c in all_chunks]
    vectors = model.encode(
        texts, batch_size=64, show_progress_bar=True, normalize_embeddings=True
    )

    print(f"4. Dang luu vao Qdrant tai {QDRANT_BASELINE_PATH} ...")
    client = QdrantClient(path=QDRANT_BASELINE_PATH)
    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=vectors.shape[1], distance=Distance.COSINE),
    )

    batch_size = 200
    for start in range(0, len(all_chunks), batch_size):
        end = min(start + batch_size, len(all_chunks))
        points = [
            PointStruct(id=i, vector=vectors[i].tolist(), payload=all_chunks[i])
            for i in range(start, end)
        ]
        client.upsert(collection_name=COLLECTION_NAME, points=points)

    print(f"\nHOAN TAT BASELINE! Da nap {len(all_chunks)} vector vao {QDRANT_BASELINE_PATH}.")


if __name__ == "__main__":
    main()