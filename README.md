# TravelMind – Phân Tích Hành Vi Khách Hàng Du Lịch

> **Đề tài 3 – Khai Thác Dữ Liệu – HK II 2025-2026**

## 🚀 Cài Đặt & Chạy

```bash
# 1. Vào thư mục dự án
cd travelmind

# 2. Cài thư viện
pip install -r requirements.txt

# 3. Chạy ứng dụng
python app.py

# 4. Mở trình duyệt
http://localhost:5000
```

## 📁 Cấu Trúc Dự Án

```
travelmind/
├── app.py                # Flask routes (entry point)
├── config.py             # Hằng số: dịch vụ, phân khúc, combo
├── data_generator.py     # Sinh bộ dữ liệu Kaggle-style (1000 GD)
├── data_processor.py     # Làm sạch, lọc, parse upload, export
├── mining_engine.py      # Apriori + FP-Growth + so sánh
├── requirements.txt
├── data/
│   ├── kaggle_travel_data.csv   # Dữ liệu thô mặc định
│   └── clean_data.csv           # Dữ liệu sau làm sạch
├── uploads/              # File upload tạm thời
├── templates/            # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html
│   ├── dataset.html
│   ├── cleaning.html
│   ├── analysis.html
│   ├── rules.html
│   └── recommend.html
└── static/
    ├── style.css
    └── app.js
```

## ✨ Tính Năng

| Tính năng | Mô tả |
|-----------|-------|
| **Dữ liệu Kaggle mặc định** | 1.000 giao dịch Kaggle-style với 15 cột |
| **Upload CSV/Excel** | Tự động nhận diện cột, ánh xạ linh hoạt |
| **Làm sạch nâng cao** | 8 bước: IQR×3 outlier, median imputation, xử lý thiếu/trùng |
| **Apriori vs FP-Growth** | Chạy và so sánh 2 thuật toán về tốc độ & kết quả |
| **Bộ lọc phân khúc KH** | Budget / Mid-range / Premium / Luxury |
| **Bộ lọc Tháng / Quý** | Lọc dữ liệu theo thời gian trước khi khai thác |
| **Tìm kiếm luật theo DV** | Gõ tên dịch vụ → lọc Antecedent / Consequent / cả hai |
| **Xuất báo cáo** | CSV + Excel (dữ liệu thô, sạch, luật, full report) |
| **Gợi ý combo** | 8 combo du lịch theo phân khúc với giá & lift thực tế |

## 📊 Bộ Dữ Liệu

Mô phỏng cấu trúc dataset Kaggle thực tế (Travel Insurance / Online Travel Agency):

| Cột | Mô tả |
|-----|-------|
| `transaction_id` | Mã giao dịch duy nhất |
| `customer_segment` | Budget / Mid-range / Premium / Luxury |
| `services` | Pipe-separated: `Khach_San\|Ve_May_Bay\|Lan_Bien` |
| `total_amount` | Tổng tiền (VNĐ) |
| `travel_month` / `travel_quarter` | Tháng / Quý đi du lịch |
| `destination` | Điểm đến (15 địa điểm VN + QT) |

## 🔬 Thuật Toán

- **Apriori** (mlxtend): Duyệt nhiều lần, sinh ứng viên từ itemset k-1
- **FP-Growth** (mlxtend): Xây FP-Tree, duyệt 2 lần, nhanh hơn với dữ liệu lớn
- Ngưỡng mặc định: `min_support=0.05`, `min_confidence=0.30`, `min_lift≥1.0`

## 📋 Yêu Cầu Môn Học

- [x] Thu thập / xây dựng dữ liệu (1.5đ)
- [x] Làm sạch dữ liệu / tăng cường (1.5đ)  
- [x] Mô hình / thuật toán (Apriori + FP-Growth) (2.0đ)
- [x] Xây dựng ứng dụng web (3.0đ)
- [ ] Trình bày báo cáo (1.0đ)
- [ ] Phân công nhóm (1.0đ)
