import pathlib

# Bang chuyen ma TCVN3 (.VnTime) sang Unicode chuan
TCVN3_MAP = str.maketrans(
    "µ¸¶·¹¨»¾¼½Æ©ÇÊÈÉËÌÐÎÏÑªÒÕÓÔÖ×ÝØÜÞßãáâä«åèæçé¬êíëìîïóñòô\u00adõøö÷ùúýûüþ®¡¢£¤¥¦§",
    "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđĂÂÊÔƠƯĐ"
)

# Cac ky tu dac trung de nhan dien file bi loi font TCVN3
TCVN3_SIGNS = ["thiÕt kÕ", "Tiªu chuÈn", "C H U È N", "PhÇn ", "§­êng"]

md_dir = pathlib.Path("data/markdown_clean")

for md_path in sorted(md_dir.glob("*.md")):
    text = md_path.read_text(encoding="utf-8")
    
    # Kiem tra xem file co bi loi TCVN3 khong
    if any(sign in text for sign in TCVN3_SIGNS):
        fixed_text = text.translate(TCVN3_MAP)
        md_path.write_text(fixed_text, encoding="utf-8")
        status = "DA CHUYEN SANG UNICODE"
        preview = fixed_text.strip().replace("\n", " ")[:180]
    else:
        status = "DA LA UNICODE SAN (GIU NGUYEN)"
        preview = text.strip().replace("\n", " ")[:180]
        
    print(f"[{md_path.name}] -> {status}")
    print(f"  Xem truoc: {preview}\n")

print("HOAN TAT SUA FONT!")