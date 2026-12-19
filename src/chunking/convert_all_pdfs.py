import pathlib
import pymupdf4llm

raw_dir = pathlib.Path("data/raw")
out_dir = pathlib.Path("data/markdown_clean")
out_dir.mkdir(parents=True, exist_ok=True)

pdf_files = list(raw_dir.rglob("*.pdf"))
print(f"Tim thay {len(pdf_files)} file PDF.\n")

for pdf_path in pdf_files:
    out_path = out_dir / f"{pdf_path.stem}.md"
    print(f"Dang chuyen doi: {pdf_path.name} ...")
    try:
        md_text = pymupdf4llm.to_markdown(str(pdf_path))
        out_path.write_text(md_text, encoding="utf-8")
        
        # In thu 200 ky tu dau de kiem tra font / scan
        preview = md_text.strip().replace("\n", " ")[:200]
        print(f"  -> Xong! Da luu: {out_path} ({len(md_text)} ky tu)")
        print(f"  -> Xem truoc: {preview}\n")
    except Exception as e:
        print(f"  -> LOI khi doc {pdf_path.name}: {e}\n")

print("HOAN TAT BUOC 5!")