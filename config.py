"""config.py – Hằng số và cấu hình toàn cục"""

SERVICES = [
    "Khach_San", "Ve_May_Bay", "Thue_Xe", "Resort",
    "Tour_Am_Thuc", "Tour_Van_Hoa", "Lan_Bien", "Spa_Thu_Gian",
    "The_Thao_Mao_Hiem", "Tour_Chup_Anh", "Du_Thuyen", "Show_Bieu_Dien",
]

SERVICE_VI = {
    "Khach_San":          "🏨 Khách Sạn",
    "Ve_May_Bay":         "✈️ Vé Máy Bay",
    "Thue_Xe":            "🚗 Thuê Xe",
    "Resort":             "🏊 Resort",
    "Tour_Am_Thuc":       "🍜 Tour Ẩm Thực",
    "Tour_Van_Hoa":       "🏛 Tour Văn Hóa",
    "Lan_Bien":           "🤿 Lặn Biển",
    "Spa_Thu_Gian":       "🧖 Spa & Thư Giãn",
    "The_Thao_Mao_Hiem":  "🎿 Thể Thao Mạo Hiểm",
    "Tour_Chup_Anh":      "📸 Tour Chụp Ảnh",
    "Du_Thuyen":          "🚢 Du Thuyền",
    "Show_Bieu_Dien":     "🎭 Show Biểu Diễn",
}

SEGMENTS = ["Budget", "Mid-range", "Premium", "Luxury"]
SEGMENT_VI = {
    "Budget":    "💚 Budget",
    "Mid-range": "💙 Mid-range",
    "Premium":   "💜 Premium",
    "Luxury":    "🌟 Luxury",
}

DESTINATIONS = [
    "Đà Nẵng","Phú Quốc","Hội An","Nha Trang","Hạ Long",
    "Đà Lạt","Hà Nội","Huế","Sapa","Côn Đảo",
    "Bangkok","Singapore","Bali","Tokyo","Seoul",
]

QUARTERS = ["Q1 (Jan–Mar)", "Q2 (Apr–Jun)", "Q3 (Jul–Sep)", "Q4 (Oct–Dec)"]
MONTHS_VI = [
    "Tháng 1","Tháng 2","Tháng 3","Tháng 4","Tháng 5","Tháng 6",
    "Tháng 7","Tháng 8","Tháng 9","Tháng 10","Tháng 11","Tháng 12",
]

# Segment → services thường đặt
SEGMENT_PATTERNS = {
    "Budget":    [["Khach_San","Ve_May_Bay"],
                  ["Khach_San","Tour_Am_Thuc"],
                  ["Ve_May_Bay","Tour_Van_Hoa"],
                  ["Khach_San","Ve_May_Bay","Tour_Am_Thuc"],
                  ["Thue_Xe","Tour_Van_Hoa"],
                  ["Khach_San","Tour_Chup_Anh"]],
    "Mid-range": [["Khach_San","Ve_May_Bay","Thue_Xe"],
                  ["Khach_San","Ve_May_Bay","Tour_Am_Thuc","Tour_Van_Hoa"],
                  ["Resort","Ve_May_Bay"],
                  ["Ve_May_Bay","Thue_Xe","Tour_Am_Thuc"],
                  ["Khach_San","Lan_Bien"],
                  ["Ve_May_Bay","Show_Bieu_Dien","Tour_Van_Hoa"]],
    "Premium":   [["Resort","Ve_May_Bay","Spa_Thu_Gian"],
                  ["Khach_San","Ve_May_Bay","Spa_Thu_Gian","Lan_Bien"],
                  ["Resort","Lan_Bien","Tour_Chup_Anh"],
                  ["Ve_May_Bay","Resort","Show_Bieu_Dien"],
                  ["Spa_Thu_Gian","Resort","Thue_Xe"],
                  ["Ve_May_Bay","Lan_Bien","Spa_Thu_Gian","Tour_Am_Thuc"]],
    "Luxury":    [["Du_Thuyen","Resort","Spa_Thu_Gian"],
                  ["Du_Thuyen","Ve_May_Bay","Lan_Bien","Spa_Thu_Gian"],
                  ["Resort","Du_Thuyen","Show_Bieu_Dien","Tour_Am_Thuc"],
                  ["Ve_May_Bay","Du_Thuyen","Spa_Thu_Gian","Tour_Chup_Anh"],
                  ["The_Thao_Mao_Hiem","Tour_Chup_Anh","Resort"],
                  ["Du_Thuyen","Resort","Ve_May_Bay","Lan_Bien","Spa_Thu_Gian"]],
}

COMBO_TEMPLATES = [
    {"title":"Combo Biển Nghỉ Dưỡng","dest":"Phú Quốc / Nha Trang","emoji":"🌊",
     "color":"#0a2342","segment":"Premium",
     "keys":["Ve_May_Bay","Khach_San","Lan_Bien","Spa_Thu_Gian"],
     "price":8_500_000,"old_price":12_000_000},
    {"title":"Combo Khám Phá Văn Hóa","dest":"Hội An / Huế","emoji":"🏛",
     "color":"#1a4040","segment":"Mid-range",
     "keys":["Ve_May_Bay","Khach_San","Tour_Van_Hoa","Tour_Am_Thuc","Show_Bieu_Dien"],
     "price":6_200_000,"old_price":9_500_000},
    {"title":"Combo Du Thuyền VIP","dest":"Hạ Long / Côn Đảo","emoji":"🚢",
     "color":"#2c1654","segment":"Luxury",
     "keys":["Du_Thuyen","Khach_San","Lan_Bien","Spa_Thu_Gian"],
     "price":15_000_000,"old_price":22_000_000},
    {"title":"Combo Mạo Hiểm & Thiên Nhiên","dest":"Đà Lạt / Sapa","emoji":"🎿",
     "color":"#1a3a1a","segment":"Mid-range",
     "keys":["Ve_May_Bay","Khach_San","The_Thao_Mao_Hiem","Tour_Chup_Anh"],
     "price":5_800_000,"old_price":8_200_000},
    {"title":"Combo Gia Đình Trọn Gói","dest":"Đà Nẵng / Phú Quốc","emoji":"👨‍👩‍👧",
     "color":"#3a1a10","segment":"Mid-range",
     "keys":["Ve_May_Bay","Khach_San","Thue_Xe","Resort","Tour_Am_Thuc"],
     "price":9_900_000,"old_price":14_500_000},
    {"title":"Combo Cuối Tuần Mini","dest":"Hà Nội / Đà Nẵng","emoji":"🌅",
     "color":"#2a2210","segment":"Budget",
     "keys":["Khach_San","Tour_Am_Thuc","Tour_Chup_Anh"],
     "price":2_800_000,"old_price":4_200_000},
    {"title":"Combo Luxury Resort","dest":"Phú Quốc / Bali","emoji":"💎",
     "color":"#1a0a30","segment":"Luxury",
     "keys":["Ve_May_Bay","Resort","Spa_Thu_Gian","Du_Thuyen","Show_Bieu_Dien"],
     "price":25_000_000,"old_price":38_000_000},
    {"title":"Combo Ẩm Thực & Văn Hóa","dest":"Hội An / Hà Nội","emoji":"🍜",
     "color":"#2a1000","segment":"Budget",
     "keys":["Khach_San","Tour_Am_Thuc","Tour_Van_Hoa","Show_Bieu_Dien"],
     "price":3_500_000,"old_price":5_200_000},
]
