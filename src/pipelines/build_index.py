import json
import pathlib
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

CHUNKS_PATH = pathlib.Path("data/chunks_json/chunks_structure.json")
QDRANT_PATH = "data/qdrant_db"
COLLECTION_NAME = "tcvn_chunks"
MODEL_NAME = "intfloat/multilingual-e5-small"


def main():
    print("1. Dang doc file chunks_structure.json ...")
    chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
    print(f"   -> Tong so doan can nap: {len(chunks)}")

    print(f"2. Dang tai mo hinh embedding ({MODEL_NAME}) ...")
    model = SentenceTransformer(MODEL_NAME)

    print("3. Dang ma hoa van ban thanh vector (se mat vai phut tren CPU) ...")
    texts = [f"passage: {c['text']}" for c in chunks]
    vectors = model.encode(
        texts,
        batch_size=64,
        show_progress_bar=True,
        normalize_embeddings=True,
    )

    print(f"4. Dang luu vao Qdrant tai thu muc {QDRANT_PATH} ...")
    client = QdrantClient(path=QDRANT_PATH)

    if client.collection_exists(COLLECTION_NAME):
        client.delete_collection(COLLECTION_NAME)

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=vectors.shape[1], distance=Distance.COSINE),
    )

    # Nap tung lo 200 vector de tranh tran RAM
    batch_size = 200
    for start in range(0, len(chunks), batch_size):
        end = min(start + batch_size, len(chunks))
        points = [
            PointStruct(
                id=i,
                vector=vectors[i].tolist(),
                payload=chunks[i],
            )
            for i in range(start, end)
        ]
        client.upsert(collection_name=COLLECTION_NAME, points=points)

    print(f"\nHOAN TAT BUOC 7! Da nap thanh cong {len(chunks)} vector vao Qdrant.")


if __name__ == "__main__":
    main()