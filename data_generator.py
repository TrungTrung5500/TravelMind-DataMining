"""
data_generator.py
Tạo bộ dữ liệu phong cách Kaggle – Travel Agency Transactions
Cấu trúc bảng mô phỏng dataset thực tế từ Kaggle (Travel Insurance / Tour Booking).
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os
from config import (SERVICES, SERVICE_VI, SEGMENTS, SEGMENT_PATTERNS,
                    DESTINATIONS)

NAMES = [
    "Nguyễn Văn An","Trần Thị Bình","Lê Minh Cường","Phạm Thị Dung",
    "Hoàng Văn Em","Vũ Thị Phương","Đặng Minh Quân","Bùi Thị Hoa",
    "Lý Văn Khánh","Trịnh Thị Lan","Ngô Văn Mạnh","Đỗ Thị Ngọc",
    "Hà Văn Phong","Mai Thị Quỳnh","Tô Minh Sơn","Cao Thị Uyên",
    "Đinh Văn Vinh","Lưu Thị Xuân","Phan Minh Yên","Dương Thị Ánh",
    "Trương Văn Bảo","Nguyễn Thị Chi","Lê Văn Đức","Phạm Thị Giang",
    "Hoàng Minh Hùng","Vũ Thị Khánh","Đặng Văn Long","Bùi Thị My",
]

CHANNELS = ["Website","App","Đại lý","Điện thoại"]

# Giá cơ bản mỗi dịch vụ (VNĐ)
SVC_PRICE = {
    "Khach_San":1_200_000,"Ve_May_Bay":2_500_000,"Thue_Xe":800_000,
    "Resort":3_500_000,"Tour_Am_Thuc":600_000,"Tour_Van_Hoa":500_000,
    "Lan_Bien":900_000,"Spa_Thu_Gian":1_100_000,"The_Thao_Mao_Hiem":1_300_000,
    "Tour_Chup_Anh":700_000,"Du_Thuyen":4_500_000,"Show_Bieu_Dien":450_000,
}

SEG_MULTIPLIER = {"Budget":0.7,"Mid-range":1.0,"Premium":1.5,"Luxury":2.8}
SEG_AGE = {
    "Budget":(20,40),"Mid-range":(25,55),"Premium":(30,60),"Luxury":(38,68)
}
SEG_TRAVELERS = {"Budget":(1,3),"Mid-range":(2,5),"Premium":(2,4),"Luxury":(1,3)}


def generate_dataset(n: int = 1000, seed: int = 42, noise_ratio: float = 0.06) -> pd.DataFrame:
    """
    Sinh bộ dữ liệu n giao dịch.
    noise_ratio: tỷ lệ hàng có vấn đề (thiếu/trùng/ngoại lệ).
    """
    rng = np.random.default_rng(seed)
    random.seed(seed)

    start = datetime(2022, 1, 1)
    rows = []

    # Xác suất chọn segment
    seg_probs = [0.30, 0.38, 0.22, 0.10]   # Budget, Mid, Premium, Luxury

    for i in range(n):
        seg = rng.choice(SEGMENTS, p=seg_probs)
        patterns = SEGMENT_PATTERNS[seg]
        base_pattern = patterns[int(rng.integers(0, len(patterns)))]
        services = list(base_pattern)

        # Thêm 0–2 dịch vụ ngẫu nhiên phù hợp segment
        extras = int(rng.integers(0, 3))
        for _ in range(extras):
            s = SERVICES[int(rng.integers(0, len(SERVICES)))]
            if s not in services:
                services.append(s)

        age_lo, age_hi = SEG_AGE[seg]
        age = int(rng.integers(age_lo, age_hi + 1))
        n_travelers = int(rng.integers(*SEG_TRAVELERS[seg]))
        dest = DESTINATIONS[int(rng.integers(0, len(DESTINATIONS)))]
        name = NAMES[int(rng.integers(0, len(NAMES)))]
        channel = CHANNELS[int(rng.integers(0, len(CHANNELS)))]

        date = start + timedelta(days=int(rng.integers(0, 730)))
        month = date.month
        quarter = (month - 1) // 3 + 1
        duration = int(rng.integers(2, 14))

        base_price = sum(SVC_PRICE.get(s, 500_000) for s in services)
        price = round(base_price * SEG_MULTIPLIER[seg] * float(rng.uniform(0.88, 1.12))
                      / 50_000) * 50_000
        price = price * n_travelers

        # Chèn noise
        issue = None
        n_noisy = int(n * noise_ratio)
        if i < 20:
            issue = "duplicate"
        elif i < n_noisy // 3 + 20:
            issue = "missing"
        elif i < int(n_noisy * 0.55) + 20:
            issue = "outlier"

        if issue == "missing":
            if rng.random() < 0.4:
                dest = None
            elif rng.random() < 0.4:
                price = np.nan
            else:
                name = None
        elif issue == "outlier":
            price = rng.choice([0, 200_000_000, -1_000_000])

        rows.append({
            "transaction_id": f"TRV{i+1:05d}",
            "customer_id":    f"KH{int(rng.integers(1, n//2)):05d}",
            "customer_name":  name,
            "age":            age,
            "gender":         rng.choice(["Nam","Nữ"]),
            "customer_segment": seg,
            "destination":    dest,
            "booking_channel": channel,
            "services":       "|".join(services),
            "num_travelers":  n_travelers,
            "travel_duration_days": duration,
            "total_amount":   price,
            "booking_date":   date.strftime("%Y-%m-%d"),
            "travel_month":   month,
            "travel_quarter": quarter,
            "_issue":         issue,
        })

    return pd.DataFrame(rows)


def save_dataset(df: pd.DataFrame, path: str = "data/kaggle_travel_data.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def load_or_generate(path: str = "data/kaggle_travel_data.csv") -> pd.DataFrame:
    if os.path.exists(path):
        return pd.read_csv(path, encoding="utf-8-sig")
    df = generate_dataset(1000)
    save_dataset(df, path)
    return df
