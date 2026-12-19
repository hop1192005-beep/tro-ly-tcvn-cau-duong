import json
import pathlib
import re

# Cau hinh metadata cho 3 bo tieu chuan
STANDARDS_META = {
    "TCVN_11823_2017": {
        "standard_code": "TCVN 11823:2017",
        "title": "Thiết kế cầu đường bộ",
        "status": "Đang hiệu lực (thay thế 22TCN 272-05)",
    },
    "TCVN4054_2005": {
        "standard_code": "TCVN 4054:2005",
        "title": "Đường ô tô - Yêu cầu thiết kế",
        "status": "Đang hiệu lực",
    },
    "22TCN_272_05": {
        "standard_code": "22TCN 272-05",
        "title": "Tiêu chuẩn thiết kế cầu",
        "status": "Hết hiệu lực (được thay thế bởi TCVN 11823:2017)",
    },
}

# Bieu thuc nhan dien tieu de dieu khoan (vd: # ..., **1.2.3 ...**, Dieu 4...)
HEADING_PATTERN = re.compile(
    r"^(#{1,6}\s+.+|(?:\*\*)?(?:Phần|Chương|Mục|Điều)\s+[\dIVX]+.*|(?:\*\*)?\d+(?:\.\d+){1,4}\.?\s+[^\n]{3,120})$",
    re.IGNORECASE,
)

MAX_CHARS = 1500
OVERLAP_CHARS = 200


def split_long_text(text: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP_CHARS):
    if len(text) <= max_chars:
        return [text]
    parts = []
    start = 0
    while start < len(text):
        end = start + max_chars
        if end < len(text):
            # Uu tien cat o dau xuong dong gan nhat de tranh cat ngang cau/bang
            newline_pos = text.rfind("\n", start + max_chars // 2, end)
            if newline_pos != -1:
                end = newline_pos
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [p for p in parts if p]


def chunk_markdown(md_path: pathlib.Path, meta: dict):
    lines = md_path.read_text(encoding="utf-8").splitlines()
    sections = []
    current_heading = "Thông tin chung"
    current_lines = []

    for line in lines:
        stripped = line.strip()
        if HEADING_PATTERN.match(stripped) and len(stripped) < 160:
            if current_lines:
                sections.append((current_heading, "\n".join(current_lines).strip()))
            current_heading = stripped.replace("#", "").replace("*", "").strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_heading, "\n".join(current_lines).strip()))

    chunks = []
    chunk_idx = 0
    for heading, body in sections:
        if len(body) < 40:
            continue
        sub_parts = split_long_text(body)
        for part_i, part in enumerate(sub_parts):
            chunk_idx += 1
            chunks.append(
                {
                    "chunk_id": f"{md_path.stem}_{chunk_idx:05d}",
                    "standard_code": meta["standard_code"],
                    "standard_title": meta["title"],
                    "status": meta["status"],
                    "section": heading,
                    "part_index": part_i + 1,
                    "text": f"[{meta['standard_code']} | {heading}]\n{part}",
                }
            )
    return chunks


def main():
    md_dir = pathlib.Path("data/markdown_clean")
    out_dir = pathlib.Path("data/chunks_json")
    out_dir.mkdir(parents=True, exist_ok=True)

    all_chunks = []
    for md_path in sorted(md_dir.glob("*.md")):
        meta = STANDARDS_META.get(
            md_path.stem,
            {
                "standard_code": md_path.stem,
                "title": md_path.stem,
                "status": "Không rõ",
            },
        )
        file_chunks = chunk_markdown(md_path, meta)
        all_chunks.extend(file_chunks)
        print(f"[{meta['standard_code']}] -> Tao duoc {len(file_chunks)} doan (chunks)")

    out_file = out_dir / "chunks_structure.json"
    out_file.write_text(
        json.dumps(all_chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nTONG CONG: {len(all_chunks)} chunks -> Da luu tai {out_file}")
    if all_chunks:
        print("\n--- Xem thu 1 chunk mau ---")
        print(json.dumps(all_chunks[5], ensure_ascii=False, indent=2)[:500])


if __name__ == "__main__":
    main()