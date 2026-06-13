"""
data_processor.py
Làm sạch dữ liệu nâng cao: xử lý thiếu, trùng, ngoại lệ (IQR),
hỗ trợ upload CSV/Excel và ánh xạ cột động.
"""
import pandas as pd
import numpy as np
import io
from config import SERVICES, SERVICE_VI


# ─── NOISE DETECTION ─────────────────────────────────────────────
def detect_issues(df: pd.DataFrame) -> dict:
    """Trả về dict thống kê các loại vấn đề."""
    stats = {
        "total": len(df),
        "duplicates": int(df.duplicated(subset=["transaction_id"]).sum()),
        "missing_dest": int(df["destination"].isna().sum()),
        "missing_price": int(df["total_amount"].isna().sum()),
        "missing_name": int(df["customer_name"].isna().sum()),
        "missing_services": int(df["services"].isna().sum()),
        "outlier_price": 0,
        "valid": 0,
    }
    # IQR-based outlier detection for total_amount
    prices = pd.to_numeric(df["total_amount"], errors="coerce").dropna()
    if len(prices) > 10:
        q1, q3 = prices.quantile(0.25), prices.quantile(0.75)
        iqr = q3 - q1
        lo, hi = q1 - 3 * iqr, q3 + 3 * iqr
        stats["outlier_price"] = int(((prices < lo) | (prices > hi)).sum())
        stats["price_lo_bound"] = round(lo)
        stats["price_hi_bound"] = round(hi)
    else:
        stats["price_lo_bound"] = 0
        stats["price_hi_bound"] = 999_999_999

    n_issue = df["_issue"].notna().sum() if "_issue" in df.columns else 0
    stats["valid"] = stats["total"] - int(n_issue)
    return stats


# ─── FULL CLEANING PIPELINE ──────────────────────────────────────
def clean_pipeline(df: pd.DataFrame) -> tuple[pd.DataFrame, list, dict]:
    """
    Returns: (cleaned_df, report_steps, before_after_stats)
    """
    report = []
    orig = len(df)
    df = df.copy()

    # ① Loại bỏ trùng lặp transaction_id
    n_before = len(df)
    df = df.drop_duplicates(subset=["transaction_id"], keep="first")
    n_dup = n_before - len(df)
    report.append({"icon":"🔁","step":"Loại bỏ trùng lặp",
                   "detail":f"Xóa {n_dup} giao dịch có transaction_id trùng",
                   "removed":n_dup})

    # ② Xử lý customer_name thiếu → điền "Khách vãng lai"
    n_miss_name = df["customer_name"].isna().sum()
    df["customer_name"] = df["customer_name"].fillna("Khách vãng lai")
    report.append({"icon":"👤","step":"Điền tên khuyết thiếu",
                   "detail":f"Điền 'Khách vãng lai' cho {n_miss_name} hàng thiếu tên",
                   "removed":0})

    # ③ Xử lý destination thiếu → xóa (không thể suy ra)
    n_miss_dest = df["destination"].isna().sum()
    df = df.dropna(subset=["destination"])
    report.append({"icon":"📍","step":"Xóa hàng thiếu điểm đến",
                   "detail":f"Xóa {n_miss_dest} hàng không có điểm đến",
                   "removed":int(n_miss_dest)})

    # ④ Xử lý services thiếu → xóa
    n_miss_svc = df["services"].isna().sum()
    df = df.dropna(subset=["services"])
    report.append({"icon":"🛎","step":"Xóa hàng thiếu dịch vụ",
                   "detail":f"Xóa {n_miss_svc} hàng không có thông tin dịch vụ",
                   "removed":int(n_miss_svc)})

    # ⑤ Xử lý total_amount thiếu → điền median theo segment
    df["total_amount"] = pd.to_numeric(df["total_amount"], errors="coerce")
    n_miss_price = df["total_amount"].isna().sum()
    if "customer_segment" in df.columns:
        df["total_amount"] = df.groupby("customer_segment")["total_amount"]\
                               .transform(lambda x: x.fillna(x.median()))
    df["total_amount"] = df["total_amount"].fillna(df["total_amount"].median())
    report.append({"icon":"💰","step":"Điền giá trị thiếu (total_amount)",
                   "detail":f"Điền median theo segment cho {n_miss_price} hàng",
                   "removed":0})

    # ⑥ IQR outlier detection & removal for total_amount
    q1 = df["total_amount"].quantile(0.25)
    q3 = df["total_amount"].quantile(0.75)
    iqr = q3 - q1
    lo = q1 - 3 * iqr
    hi = q3 + 3 * iqr
    n_before = len(df)
    df = df[(df["total_amount"] >= max(lo, 0)) & (df["total_amount"] <= hi)]
    n_out = n_before - len(df)
    report.append({"icon":"📊","step":"Lọc ngoại lệ IQR (total_amount)",
                   "detail":f"Khoảng hợp lệ [{int(lo):,}đ, {int(hi):,}đ]; loại {n_out} hàng",
                   "removed":n_out})

    # ⑦ Loại giao dịch đã hủy
    if "booking_status" in df.columns:
        n_before = len(df)
        df = df[df["booking_status"] != "Đã hủy"]
        n_cancel = n_before - len(df)
    else:
        n_cancel = 0
    report.append({"icon":"❌","step":"Loại giao dịch đã hủy",
                   "detail":f"Xóa {n_cancel} giao dịch có trạng thái 'Đã hủy'",
                   "removed":n_cancel})

    # ⑧ Xử lý cột _issue (nội bộ)
    df = df.drop(columns=["_issue"], errors="ignore").reset_index(drop=True)

    # ⑨ Chuẩn hóa total_amount
    df["total_amount"] = df["total_amount"].astype(int)

    stats = {"original": orig, "cleaned": len(df), "removed": orig - len(df)}
    return df, report, stats


# ─── FILTER HELPERS ──────────────────────────────────────────────
def filter_by_segment(df: pd.DataFrame, segment: str) -> pd.DataFrame:
    if not segment or segment == "all":
        return df
    return df[df["customer_segment"] == segment]


def filter_by_period(df: pd.DataFrame, period_type: str, period_val) -> pd.DataFrame:
    """period_type: 'month' | 'quarter' | 'all'"""
    if not period_type or period_type == "all" or period_val is None:
        return df
    if period_type == "month":
        return df[df["travel_month"] == int(period_val)]
    if period_type == "quarter":
        return df[df["travel_quarter"] == int(period_val)]
    return df


# ─── TRANSACTION BUILDER ─────────────────────────────────────────
def build_transactions(df: pd.DataFrame) -> list:
    txs = []
    for _, row in df.iterrows():
        if pd.notna(row.get("services")) and str(row["services"]).strip():
            svcs = [s.strip() for s in str(row["services"]).split("|") if s.strip()]
            if svcs:
                txs.append(svcs)
    return txs


def build_binary_matrix(transactions: list) -> pd.DataFrame:
    from mlxtend.preprocessing import TransactionEncoder
    te = TransactionEncoder()
    arr = te.fit_transform(transactions)
    return pd.DataFrame(arr, columns=te.columns_)


# ─── UPLOAD PARSER ───────────────────────────────────────────────

# Keywords that signal a column IS a travel service (used for binary-flag detection)
_SERVICE_KEYWORDS = [
    # Accommodation
    "hotel","khach_san","khachsan","accommodation","lodging","motel","hostel",
    "resort","villa","apartment","homestay",
    # Transport
    "flight","ve_may_bay","vemaybay","airline","air","plane","fly",
    "car","thue_xe","thuexe","rental","rent","taxi","transfer","bus","train",
    "cruise","du_thuyen","duthuyen","boat","ferry","ship","yacht",
    # Activities
    "tour","excursion","sightseeing","activity","trip",
    "diving","lan_bien","lanbien","snorkel","swim","beach","water",
    "spa","massage","wellness","relax","thu_gian","thugian",
    "adventure","sport","the_thao","thethao","hiking","trekking","extreme",
    "photo","photography","tour_chup_anh","tourchupAnh",
    # Entertainment / Food
    "restaurant","food","dining","meal","cuisine","am_thuc","amthuc",
    "show","entertainment","concert","theater","bieu_dien","bieudien",
    "culture","museum","heritage","van_hoa","vanhoa","historical",
    "golf","tennis","sport",
    # Insurance / extras common in Kaggle Travel Insurance
    "insurance","travel_insurance","cover","plan","package",
]

# Separators used in concatenated-list columns
_LIST_SEPS = ["|", ",", ";", "/", " & ", " + "]


def parse_upload(file_storage) -> tuple[pd.DataFrame, list]:
    """
    Read CSV / Excel upload, auto-map columns, and reconstruct the
    'services' column when it is absent.

    Reconstruction tries five strategies in order:
      S1 – Renamed synonym already mapped (services / items / dich_vu …)
      S2 – Any text column whose values look like pipe/comma-separated lists
      S3 – Binary/boolean flag columns whose names match travel-service keywords
      S4 – All binary/boolean columns in the file (generic basket format)
      S5 – A single categorical column whose distinct values look like service names

    Returns: (df, warnings)   warnings is a list of human-readable strings.
    """
    warnings: list[str] = []

    # ── Read file ────────────────────────────────────────────────
    fname = file_storage.filename.lower()
    df = _read_file(file_storage, fname)          # raises ValueError on failure
    df.columns = [str(c).strip() for c in df.columns]

    # ── Column mapping ───────────────────────────────────────────
    col_map = _auto_map_columns(df.columns.tolist())
    df = df.rename(columns=col_map)

    # ── Ensure transaction_id ────────────────────────────────────
    if "transaction_id" not in df.columns:
        df.insert(0, "transaction_id", [f"TX{i+1:05d}" for i in range(len(df))])
        warnings.append("ℹ️  Không tìm thấy cột ID – đã tự tạo transaction_id.")

    # ── Reconstruct 'services' if absent ────────────────────────
    if "services" not in df.columns or df["services"].isna().all():
        svc_col, method, detail = _reconstruct_services(df)
        if svc_col is not None:
            df["services"] = svc_col
            warnings.append(f"⚙️  Tự động tạo cột 'services' bằng {method}: {detail}")
        else:
            raise ValueError(
                "Không thể tạo cột dịch vụ tự động.\n"
                "Hãy đảm bảo file có:\n"
                "  • Cột 'services' / 'items' chứa danh sách dịch vụ phân cách bởi '|' hoặc ','\n"
                "  • Hoặc các cột nhị phân (0/1) tên theo từng dịch vụ (vd: Hotel, Flight, Spa)"
            )

    # ── Validate non-empty services ──────────────────────────────
    n_empty = df["services"].isna().sum() + (df["services"].astype(str).str.strip() == "").sum()
    if n_empty > 0:
        warnings.append(f"⚠️  {n_empty} hàng có dịch vụ rỗng – sẽ bị loại ở bước làm sạch.")

    # ── Derive travel_month / travel_quarter from booking_date ──
    if "booking_date" in df.columns:
        try:
            dates = pd.to_datetime(df["booking_date"], errors="coerce")
            if "travel_month" not in df.columns:
                df["travel_month"] = dates.dt.month.fillna(1).astype(int)
            if "travel_quarter" not in df.columns:
                df["travel_quarter"] = dates.dt.quarter.fillna(1).astype(int)
        except Exception:
            pass

    # ── Fill missing optional columns ────────────────────────────
    _optional = [
        ("customer_segment", "Mid-range"),
        ("destination",      "Không rõ"),
        ("travel_month",     1),
        ("travel_quarter",   1),
        ("customer_name",    "Khách hàng"),
        ("total_amount",     0),
    ]
    for col, default in _optional:
        if col not in df.columns:
            df[col] = default
            warnings.append(f"ℹ️  Thiếu cột '{col}' – điền mặc định '{default}'.")

    # ── Infer customer_segment from total_amount if missing ──────
    if (df["customer_segment"] == "Mid-range").all() and "total_amount" in df.columns:
        df["customer_segment"] = _infer_segment(
            pd.to_numeric(df["total_amount"], errors="coerce"))
        warnings.append("ℹ️  Tự động phân khúc KH theo total_amount (Budget/Mid/Premium/Luxury).")

    df["_issue"] = None
    return df, warnings


# ─── RECONSTRUCTION ENGINE ───────────────────────────────────────

def _reconstruct_services(df: pd.DataFrame):
    """
    Try five strategies to produce a pipe-separated 'services' Series.
    Returns (Series | None, method_name, detail_string).
    """

    # ── S1: already present under another name (handled by rename) ──
    # (handled upstream; this is a safety re-check)
    for alias in ("items", "dich_vu", "service_list", "products", "packages"):
        if alias in df.columns:
            col = df[alias].astype(str).str.strip()
            if col.str.len().gt(0).any():
                return col, "S1 (alias column)", f"cột '{alias}'"

    # ── S2: Text column with list-like values (pipe / comma / semi) ──
    for col in df.select_dtypes(include="object").columns:
        if col in ("transaction_id", "customer_name", "destination",
                   "booking_date", "customer_segment", "gender",
                   "booking_channel", "booking_status"):
            continue
        sample = df[col].dropna().astype(str).head(50)
        if len(sample) == 0:
            continue
        # Count rows that contain at least one separator
        sep_hits = sum(
            any(sep in val for sep in _LIST_SEPS)
            for val in sample
        )
        if sep_hits / len(sample) >= 0.4:          # ≥40 % rows look like lists
            # Normalise separator to "|"
            normalised = df[col].astype(str).apply(_normalise_list)
            return normalised, "S2 (list-like column)", f"cột '{col}'"

    # ── S3: Binary flag columns matching service keywords ──────────
    flag_cols = _find_binary_columns(df)
    svc_flag_cols = [
        c for c in flag_cols
        if any(kw in c.lower().replace(" ", "_").replace("-", "_")
               for kw in _SERVICE_KEYWORDS)
    ]
    if len(svc_flag_cols) >= 2:
        svc_series = _binary_cols_to_services(df, svc_flag_cols)
        return svc_series, "S3 (binary service flags)", \
               f"{len(svc_flag_cols)} cột: {', '.join(svc_flag_cols[:5])}{'…' if len(svc_flag_cols)>5 else ''}"

    # ── S4: All binary/boolean columns (generic market-basket) ────
    if len(flag_cols) >= 2:
        svc_series = _binary_cols_to_services(df, flag_cols)
        return svc_series, "S4 (all binary columns as items)", \
               f"{len(flag_cols)} cột: {', '.join(flag_cols[:5])}{'…' if len(flag_cols)>5 else ''}"

    # ── S5: Single categorical column whose values = service names ─
    for col in df.select_dtypes(include="object").columns:
        if col in ("transaction_id", "customer_name", "destination",
                   "booking_date", "customer_segment", "gender",
                   "booking_channel", "booking_status"):
            continue
        uniq = df[col].dropna().unique()
        # Low cardinality (2–30 distinct values) and keyword match
        if 2 <= len(uniq) <= 30:
            kw_hits = sum(
                any(kw in str(v).lower().replace(" ", "_") for kw in _SERVICE_KEYWORDS)
                for v in uniq
            )
            if kw_hits / len(uniq) >= 0.5:
                # Each row is ONE service; the transaction = row itself
                return df[col].astype(str), "S5 (categorical service column)", f"cột '{col}'"

    return None, None, None


# ─── HELPERS ─────────────────────────────────────────────────────

def _read_file(file_storage, fname: str) -> pd.DataFrame:
    """Read CSV or Excel; try multiple encodings for CSV."""
    try:
        if fname.endswith(".csv"):
            raw = file_storage.read()
            for enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252", "iso-8859-1"):
                try:
                    return pd.read_csv(io.StringIO(raw.decode(enc)))
                except Exception:
                    continue
            raise ValueError("Không giải mã được file CSV (đã thử utf-8, latin-1, cp1252).")
        elif fname.endswith((".xlsx", ".xls")):
            return pd.read_excel(file_storage)
        else:
            raise ValueError("Chỉ hỗ trợ .csv, .xlsx, .xls")
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"Lỗi đọc file: {e}")


def _normalise_list(value: str) -> str:
    """Convert comma / semicolon / slash lists to pipe-separated."""
    if pd.isna(value) or str(value).strip() in ("", "nan"):
        return ""
    val = str(value).strip()
    for sep in (",", ";", " & ", " + ", "/"):
        if sep in val:
            parts = [p.strip() for p in val.split(sep) if p.strip()]
            return "|".join(parts)
    return val   # already single item or pipe-separated


def _find_binary_columns(df: pd.DataFrame) -> list[str]:
    """
    Return column names that are binary: values ∈ {0,1} or {True,False}
    or {Yes,No} or {y,n} – covering both int/float and object dtypes.
    """
    result = []
    for col in df.columns:
        if col in ("transaction_id", "_issue"):
            continue
        series = df[col].dropna()
        if len(series) == 0:
            continue
        uniq = set(series.unique())
        # Bool dtype
        if df[col].dtype == bool:
            result.append(col)
            continue
        # Numeric 0/1
        if df[col].dtype in (int, float, "int64", "float64", "int32", "float32"):
            num_uniq = set(series.dropna().astype(float).unique())
            if num_uniq.issubset({0.0, 1.0}):
                result.append(col)
            continue
        # Object: yes/no, y/n, true/false, 1/0
        str_uniq = {str(v).strip().lower() for v in uniq}
        if str_uniq.issubset({"0","1","yes","no","y","n","true","false","✓","✗","x",""}):
            result.append(col)
    return result


def _binary_cols_to_services(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    """
    For each row, collect column names where the value is truthy (1/True/Yes).
    Return a pipe-separated Series of active service names.
    """
    _truthy = {"1", "yes", "y", "true", "✓", "x"}

    def row_services(row):
        active = []
        for col in cols:
            val = row[col]
            if pd.isna(val):
                continue
            if isinstance(val, bool):
                if val:
                    active.append(col)
            elif isinstance(val, (int, float)):
                if val == 1:
                    active.append(col)
            else:
                if str(val).strip().lower() in _truthy:
                    active.append(col)
        return "|".join(active) if active else None

    return df[cols].apply(row_services, axis=1)


def _infer_segment(amounts: pd.Series) -> pd.Series:
    """Assign Budget/Mid-range/Premium/Luxury quartile-based."""
    q1 = amounts.quantile(0.25)
    q2 = amounts.quantile(0.50)
    q3 = amounts.quantile(0.75)

    def classify(v):
        if pd.isna(v):      return "Mid-range"
        if v <= q1:         return "Budget"
        if v <= q2:         return "Mid-range"
        if v <= q3:         return "Premium"
        return "Luxury"

    return amounts.map(classify)


def _auto_map_columns(cols: list) -> dict:
    """Map common/foreign column names to internal standard names."""
    mapping = {}
    lower = {c.lower().strip(): c for c in cols}

    synonyms = {
        "transaction_id":    ["transaction_id","order_id","booking_id","id","ma_gd",
                               "transaction id","invoice","invoice no","bill_id"],
        "customer_name":     ["customer_name","name","ten_kh","customer","ho_ten",
                               "full_name","khach_hang","client","client_name","cust_name"],
        "customer_segment":  ["customer_segment","segment","phan_khuc","tier",
                               "customer_tier","membership","loyalty_tier","grade"],
        "destination":       ["destination","diem_den","location","city","des","place",
                               "country","region","travel_destination","dest"],
        "services":          ["services","items","dich_vu","service_list","products",
                               "packages","package","service","purchased","bought"],
        "total_amount":      ["total_amount","total","amount","price","tong_tien",
                               "revenue","gia_tien","cost","spend","net_sales",
                               "net sales","gross_amount","value"],
        "booking_date":      ["booking_date","date","ngay_dat","order_date",
                               "created_at","purchase_date","transaction_date",
                               "travel_date","date of purchase"],
        "travel_month":      ["travel_month","month","thang"],
        "travel_quarter":    ["travel_quarter","quarter","quy"],
        "age":               ["age","tuoi","customer_age","cust_age"],
        "gender":            ["gender","gioi_tinh","sex"],
        "booking_channel":   ["booking_channel","channel","source","distribution_channel",
                               "distribution channel","booking_source"],
        "booking_status":    ["booking_status","status","trang_thai","claim",
                               "order_status","transaction_status"],
        "num_travelers":     ["num_travelers","travelers","passengers","pax","group_size",
                               "number of passengers"],
        "travel_duration_days":["travel_duration_days","duration","days","length_of_stay",
                                "duration (days)","stay_duration"],
    }
    for std, syns in synonyms.items():
        for syn in syns:
            if syn in lower:
                mapping[lower[syn]] = std
                break
    return mapping


# ─── SERVICE FREQUENCY ───────────────────────────────────────────
def service_frequency(df: pd.DataFrame) -> list:
    counts = {}
    for _, row in df.iterrows():
        if pd.notna(row.get("services")):
            for s in str(row["services"]).split("|"):
                s = s.strip()
                if s:
                    counts[s] = counts.get(s, 0) + 1
    return sorted(counts.items(), key=lambda x: x[1], reverse=True)


# ─── EXPORT ──────────────────────────────────────────────────────
def export_df_to_excel(sheets: dict, path: str):
    """sheets = {'Sheet1': df1, 'Sheet2': df2}"""
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name[:31], index=False)