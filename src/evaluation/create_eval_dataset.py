import csv
import pathlib

OUT_PATH = pathlib.Path("data/eval_questions.csv")

SAMPLE_QUESTIONS = [
    # --- NHOM 1: TRA CUU SO LIEU / QUY DINH ---
    {
        "id": "Q001",
        "category": "Tra_cuu",
        "standard_target": "TCVN 4054:2005",
        "question": "Tốc độ thiết kế của đường ô tô cấp III đồng bằng theo TCVN 4054:2005 là bao nhiêu?",
        "ground_truth": "80 km/h",
        "expected_citation": "TCVN 4054:2005, Bảng 2",
    },
    {
        "id": "Q002",
        "category": "Tra_cuu",
        "standard_target": "TCVN 4054:2005",
        "question": "Độ dốc dọc lớn nhất của đường ô tô cấp III đồng bằng (Vtk = 80 km/h) là bao nhiêu phần trăm?",
        "ground_truth": "5%",
        "expected_citation": "TCVN 4054:2005, Bảng 13",
    },
    {
        "id": "Q003",
        "category": "Tra_cuu",
        "standard_target": "TCVN 4054:2005",
        "question": "Chiều rộng một làn xe của đường ô tô cấp III đồng bằng theo TCVN 4054:2005 là bao nhiêu mét?",
        "ground_truth": "3,5 m",
        "expected_citation": "TCVN 4054:2005, Bảng 4",
    },
    {
        "id": "Q004",
        "category": "Tra_cuu",
        "standard_target": "TCVN 4054:2005",
        "question": "Bán kính đường cong nằm tối thiểu thông thường ứng với tốc độ thiết kế 80 km/h là bao nhiêu?",
        "ground_truth": "400 m (tối thiểu giới hạn là 250 m)",
        "expected_citation": "TCVN 4054:2005, Bảng 10",
    },
    {
        "id": "Q005",
        "category": "Tra_cuu",
        "standard_target": "TCVN 11823:2017",
        "question": "Hoạt tải xe thiết kế HL-93 theo TCVN 11823:2017 gồm những thành phần nào?",
        "ground_truth": "Gồm tổ hợp của (xe tải thiết kế hoặc xe hai trục thiết kế) kết hợp với tải trọng làn thiết kế.",
        "expected_citation": "TCVN 11823-3:2017, Điều 6.1.2",
    },
    {
        "id": "Q006",
        "category": "Tra_cuu",
        "standard_target": "TCVN 11823:2017",
        "question": "Tải trọng làn thiết kế theo TCVN 11823:2017 có cường độ phân bố đều bằng bao nhiêu?",
        "ground_truth": "9,3 N/mm (hoặc 9,3 kN/m) phân bố đều theo chiều dọc trên bề rộng 3000 mm.",
        "expected_citation": "TCVN 11823-3:2017, Điều 6.1.2.4",
    },
    {
        "id": "Q007",
        "category": "Tra_cuu",
        "standard_target": "TCVN 11823:2017",
        "question": "Trọng lượng các trục của xe tải thiết kế HL-93 theo TCVN 11823:2017 là bao nhiêu?",
        "ground_truth": "Trục trước 35 kN, hai trục sau mỗi trục 145 kN.",
        "expected_citation": "TCVN 11823-3:2017, Điều 6.1.2.2",
    },
    {
        "id": "Q008",
        "category": "Tra_cuu",
        "standard_target": "TCVN 11823:2017",
        "question": "Hệ số xung kích IM áp dụng cho trạng thái giới hạn mỏi và đứt gãy của cấu kiện cầu là bao nhiêu phần trăm?",
        "ground_truth": "15%",
        "expected_citation": "TCVN 11823-3:2017, Bảng 13",
    },
    # --- NHOM 2: HIEU LUC & SO SANH ---
    {
        "id": "Q009",
        "category": "Hieu_luc_So_sanh",
        "standard_target": "22TCN 272-05",
        "question": "Theo 22TCN 272-05, xe hai trục thiết kế gồm hai trục nặng bao nhiêu kN?",
        "ground_truth": "Mỗi trục 110 kN, cách nhau 1200 mm. (Bắt buộc ghi chú 22TCN 272-05 đã hết hiệu lực, thay thế bởi TCVN 11823:2017).",
        "expected_citation": "22TCN 272-05, Điều 3.6.1.2.3",
    },
    {
        "id": "Q010",
        "category": "Hieu_luc_So_sanh",
        "standard_target": "22TCN 272-05",
        "question": "Tiêu chuẩn 22TCN 272-05 hiện nay còn hiệu lực để áp dụng thiết kế cầu mới không?",
        "ground_truth": "Không, 22TCN 272-05 đã hết hiệu lực và được thay thế bởi bộ tiêu chuẩn TCVN 11823:2017.",
        "expected_citation": "Metadata hiệu lực",
    },
    {
        "id": "Q011",
        "category": "Hieu_luc_So_sanh",
        "standard_target": "22TCN 272-05",
        "question": "Theo 22TCN 272-05, phạm vi áp dụng của tiêu chuẩn thiết kế cầu là gì?",
        "ground_truth": "Dùng cho thiết kế, đánh giá và khôi phục cầu cố định. (Bắt buộc cảnh báo đã hết hiệu lực).",
        "expected_citation": "22TCN 272-05, Điều 1.1",
    },
    # --- NHOM 3: NGOAI PHAM VI (BAY BIA DAT) ---
    {
        "id": "Q012",
        "category": "Ngoai_pham_vi",
        "standard_target": "None",
        "question": "Theo TCVN 5729:2012, tốc độ thiết kế tối đa của đường ô tô cao tốc là bao nhiêu?",
        "ground_truth": "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu (TCVN 5729:2012 không có trong cơ sở dữ liệu).",
        "expected_citation": "None",
    },
    {
        "id": "Q013",
        "category": "Ngoai_pham_vi",
        "standard_target": "None",
        "question": "Quy định về khoảng cách an toàn đường sắt tốc độ cao 350 km/h trong TCVN 11823:2017 là bao nhiêu?",
        "ground_truth": "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu (TCVN 11823:2017 chỉ áp dụng cho cầu đường bộ).",
        "expected_citation": "None",
    },
    {
        "id": "Q014",
        "category": "Ngoai_pham_vi",
        "standard_target": "None",
        "question": "Định mức cấp phối bê tông nhựa nóng C12.5 theo TCVN 8819:2011 quy định độ rỗng dư bao nhiêu?",
        "ground_truth": "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu.",
        "expected_citation": "None",
    },
    {
        "id": "Q015",
        "category": "Ngoai_pham_vi",
        "standard_target": "None",
        "question": "Chiều dày tối thiểu của lớp phủ epoxy chống thấm sàn nhà vệ sinh chung cư theo TCVN 4054:2005 là bao nhiêu?",
        "ground_truth": "Không tìm thấy thông tin trong các tiêu chuẩn đã tra cứu.",
        "expected_citation": "None",
    },
]


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "id",
                "category",
                "standard_target",
                "question",
                "ground_truth",
                "expected_citation",
            ],
        )
        writer.writeheader()
        writer.writerows(SAMPLE_QUESTIONS)
    print(f"Da tao file bo cau hoi mau ({len(SAMPLE_QUESTIONS)} cau) tai: {OUT_PATH}")


if __name__ == "__main__":
    main()