"""
app.py – TravelMind: Phân Tích Hành Vi Khách Hàng Du Lịch
Đề tài 3 – Khai Thác Dữ Liệu – HK II 2025-2026
"""
import os, io, json, math
from datetime import datetime

import pandas as pd
from flask import (Flask, render_template, request, jsonify,
                   redirect, url_for, send_file, flash, session)
from werkzeug.utils import secure_filename

from config import SERVICE_VI, SERVICES, SEGMENTS, SEGMENT_VI, MONTHS_VI, QUARTERS
from data_generator import load_or_generate, generate_dataset, save_dataset
from data_processor import (detect_issues, clean_pipeline, filter_by_segment,
                             filter_by_period, build_transactions,
                             build_binary_matrix, service_frequency,
                             parse_upload, export_df_to_excel)
from mining_engine import (run_algorithm, run_both, generate_rules,
                            serialise_itemsets, serialise_rules,
                            build_comparison, build_combos)

# ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "travelmind_2025_secret"
app.config["UPLOAD_FOLDER"]  = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024   # 100 MB

DATA_DIR   = "data"
RAW_PATH   = os.path.join(DATA_DIR, "kaggle_travel_data.csv")
CLEAN_PATH = os.path.join(DATA_DIR, "clean_data.csv")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs("uploads", exist_ok=True)

# Bootstrap default dataset
if not os.path.exists(RAW_PATH):
    df0 = generate_dataset(1000)
    save_dataset(df0, RAW_PATH)


# ─── helpers ─────────────────────────────────────────────────────
def _load_raw():  return pd.read_csv(RAW_PATH, encoding="utf-8-sig")
def _load_clean():
    if os.path.exists(CLEAN_PATH):
        return pd.read_csv(CLEAN_PATH, encoding="utf-8-sig")
    return None

def _page_slice(df, page, per=25):
    total = len(df); pages = math.ceil(total / per)
    start = (page-1)*per
    return df.iloc[start:start+per], total, pages


# ══════════════════════════════════════════════════════════════════
#  INDEX
# ══════════════════════════════════════════════════════════════════
@app.route("/")
def index():
    df = _load_raw()
    issues = detect_issues(df)
    df_clean = _load_clean()
    clean_ok = df_clean is not None
    return render_template("index.html",
        issues=issues, clean_ok=clean_ok,
        service_vi=SERVICE_VI, segments=SEGMENT_VI)


# ══════════════════════════════════════════════════════════════════
#  DATASET
# ══════════════════════════════════════════════════════════════════
@app.route("/dataset")
def dataset():
    df = _load_raw()
    page = int(request.args.get("page", 1))
    seg_filter = request.args.get("segment", "all")
    issue_filter = request.args.get("issue", "all")

    dff = df.copy()
    if seg_filter != "all":
        dff = dff[dff["customer_segment"] == seg_filter]
    if issue_filter != "all":
        if issue_filter == "ok":
            dff = dff[dff["_issue"].isna()]
        else:
            dff = dff[dff["_issue"] == issue_filter]

    subset, total, total_pages = _page_slice(dff, page)
    issues_stat = detect_issues(df)

    rows = []
    for _, r in subset.iterrows():
        svcs = [SERVICE_VI.get(s.strip(), s.strip())
                for s in str(r.get("services","")).split("|") if s.strip()]
        try:
            amt = f"{int(float(r['total_amount'])):,}đ" if pd.notna(r["total_amount"]) else "–"
        except:
            amt = str(r["total_amount"])
        rows.append({
            "tid":      r.get("transaction_id","–"),
            "name":     r.get("customer_name","–") if pd.notna(r.get("customer_name")) else "–",
            "age":      r.get("age","–"),
            "gender":   r.get("gender","–"),
            "segment":  r.get("customer_segment","–"),
            "dest":     r.get("destination","–") if pd.notna(r.get("destination")) else "–",
            "services": svcs,
            "amount":   amt,
            "date":     r.get("booking_date","–"),
            "month":    r.get("travel_month","–"),
            "quarter":  r.get("travel_quarter","–"),
            "channel":  r.get("booking_channel","–"),
            "issue":    r.get("_issue") if pd.notna(r.get("_issue","")) else None,
        })

    return render_template("dataset.html",
        rows=rows, page=page, total_pages=total_pages, total=total,
        seg_filter=seg_filter, issue_filter=issue_filter,
        issues_stat=issues_stat, segments=SEGMENT_VI)


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files or request.files["file"].filename == "":
        flash("Chưa chọn file.", "error"); return redirect(url_for("dataset"))
    f = request.files["file"]
    try:
        df, warns = parse_upload(f)
        # Backup raw
        df.to_csv(RAW_PATH, index=False, encoding="utf-8-sig")
        # Remove old clean file
        if os.path.exists(CLEAN_PATH): os.remove(CLEAN_PATH)
        for w in warns:
            flash(w, "warn")
        flash(f"✅ Tải lên thành công! {len(df):,} giao dịch.", "success")
    except ValueError as e:
        flash(f"❌ Lỗi: {e}", "error")
    return redirect(url_for("dataset"))


@app.route("/reset_data")
def reset_data():
    df = generate_dataset(1000)
    save_dataset(df, RAW_PATH)
    if os.path.exists(CLEAN_PATH): os.remove(CLEAN_PATH)
    flash("🔄 Đã reset về bộ dữ liệu Kaggle mặc định (1.000 giao dịch).", "success")
    return redirect(url_for("dataset"))


# ══════════════════════════════════════════════════════════════════
#  CLEANING
# ══════════════════════════════════════════════════════════════════
@app.route("/cleaning")
def cleaning():
    df = _load_raw()
    issues = detect_issues(df)
    issue_rows = df[df["_issue"].notna()].head(40)
    sample = []
    for _, r in issue_rows.iterrows():
        try: amt = int(float(r["total_amount"])) if pd.notna(r["total_amount"]) else None
        except: amt = None
        sample.append({
            "tid":   r.get("transaction_id","–"),
            "name":  r.get("customer_name","–"),
            "issue": r.get("_issue","–"),
            "dest":  r.get("destination","–") if pd.notna(r.get("destination","")) else None,
            "amount":amt,
        })
    clean_ok = os.path.exists(CLEAN_PATH)
    clean_stats = None
    if clean_ok:
        dc = _load_clean()
        clean_stats = {
            "total": len(dc),
            "destinations": dc["destination"].nunique(),
            "avg_price": int(dc["total_amount"].mean()),
            "avg_svcs": round(dc["services"].apply(lambda x:len(str(x).split("|"))).mean(),1),
            "segments": dc["customer_segment"].value_counts().to_dict(),
        }
    return render_template("cleaning.html",
        issues=issues, sample=sample,
        clean_ok=clean_ok, clean_stats=clean_stats)


@app.route("/api/clean", methods=["POST"])
def api_clean():
    df = _load_raw()
    df_c, report, stats = clean_pipeline(df)
    df_c.to_csv(CLEAN_PATH, index=False, encoding="utf-8-sig")
    return jsonify({"ok": True, "report": report, "stats": stats})


# ══════════════════════════════════════════════════════════════════
#  ANALYSIS  (Apriori vs FP-Growth + Month/Quarter filter)
# ══════════════════════════════════════════════════════════════════
@app.route("/analysis")
def analysis():
    df_c = _load_clean()
    if df_c is None:
        flash("Vui lòng làm sạch dữ liệu trước.", "warn")
        return redirect(url_for("cleaning"))
    freq = service_frequency(df_c)
    freq_display = [(SERVICE_VI.get(k,k), v) for k,v in freq]
    seg_counts = df_c["customer_segment"].value_counts().to_dict() if "customer_segment" in df_c.columns else {}
    return render_template("analysis.html",
        freq=freq_display, max_freq=freq[0][1] if freq else 1,
        clean_count=len(df_c), seg_counts=seg_counts,
        segments=SEGMENT_VI, months=MONTHS_VI, quarters=QUARTERS)


@app.route("/api/run_mining", methods=["POST"])
def api_run_mining():
    df_c = _load_clean()
    if df_c is None:
        return jsonify({"error":"Chưa làm sạch dữ liệu"}), 400

    body       = request.get_json()
    min_sup    = float(body.get("min_support",  0.05))
    min_conf   = float(body.get("min_confidence",0.30))
    min_lift   = float(body.get("min_lift",      1.0))
    algo       = body.get("algo", "both")        # apriori | fpgrowth | both
    segment    = body.get("segment", "all")
    period_type= body.get("period_type","all")
    period_val = body.get("period_val", None)

    # Apply filters
    dff = filter_by_segment(df_c, segment)
    dff = filter_by_period(dff, period_type, period_val)
    if len(dff) < 5:
        return jsonify({"error":f"Dữ liệu sau lọc còn {len(dff)} hàng – quá ít."}), 400

    txs   = build_transactions(dff)
    df_enc= build_binary_matrix(txs)

    if algo == "both":
        res = run_both(df_enc, min_sup, min_conf, min_lift)
        comparison = build_comparison(res)
        # Return both
        out = {
            "comparison": comparison,
            "apriori": {
                "itemsets": serialise_itemsets(res["apriori"]["freq"]),
                "rules":    serialise_rules(res["apriori"]["rules"]),
                "n_itemsets":res["apriori"]["n_itemsets"],
                "n_rules":   res["apriori"]["n_rules"],
                "elapsed_ms":res["apriori"]["elapsed_ms"],
            },
            "fpgrowth": {
                "itemsets": serialise_itemsets(res["fpgrowth"]["freq"]),
                "rules":    serialise_rules(res["fpgrowth"]["rules"]),
                "n_itemsets":res["fpgrowth"]["n_itemsets"],
                "n_rules":   res["fpgrowth"]["n_rules"],
                "elapsed_ms":res["fpgrowth"]["elapsed_ms"],
            },
            "filter_info": {
                "segment":    segment,
                "period_type":period_type,
                "period_val": period_val,
                "n_transactions": len(txs),
            }
        }
    else:
        freq, elapsed = run_algorithm(df_enc, algo, min_sup)
        rules = generate_rules(freq, min_conf, min_lift) if not freq.empty else pd.DataFrame()
        rules_list = serialise_rules(rules)
        out = {
            "algo": algo,
            "itemsets":  serialise_itemsets(freq),
            "rules":     rules_list,
            "n_itemsets":len(freq),
            "n_rules":   len(rules),
            "elapsed_ms":round(elapsed*1000,2),
            "filter_info": {"segment":segment,"period_type":period_type,
                            "period_val":period_val,"n_transactions":len(txs)},
        }
    return jsonify(out)


# ══════════════════════════════════════════════════════════════════
#  RULES  (search by service)
# ══════════════════════════════════════════════════════════════════
@app.route("/rules")
def rules():
    df_c = _load_clean()
    if df_c is None:
        flash("Vui lòng làm sạch dữ liệu trước.", "warn")
        return redirect(url_for("cleaning"))
    return render_template("rules.html",
        clean_count=len(df_c), service_vi=SERVICE_VI,
        segments=SEGMENT_VI, months=MONTHS_VI, quarters=QUARTERS)


@app.route("/api/get_rules", methods=["POST"])
def api_get_rules():
    """Load rules với tham số và trả về JSON; dùng cho trang Rules."""
    body = request.get_json()
    min_sup  = float(body.get("min_support",  0.05))
    min_conf = float(body.get("min_confidence",0.30))
    min_lift = float(body.get("min_lift",     1.0))
    algo     = body.get("algo","apriori")
    segment  = body.get("segment","all")
    period_type = body.get("period_type","all")
    period_val  = body.get("period_val", None)

    df_c = _load_clean()
    if df_c is None:
        return jsonify({"error":"Chưa làm sạch dữ liệu"}), 400

    dff = filter_by_segment(df_c, segment)
    dff = filter_by_period(dff, period_type, period_val)
    if len(dff) < 5:
        return jsonify({"error":f"Còn {len(dff)} hàng sau lọc – quá ít."}), 400

    txs    = build_transactions(dff)
    df_enc = build_binary_matrix(txs)
    freq, _ = run_algorithm(df_enc, algo, min_sup)
    rules_df = generate_rules(freq, min_conf, min_lift) if not freq.empty else pd.DataFrame()
    rules_list = serialise_rules(rules_df, top=200)
    return jsonify({"rules": rules_list, "n_rules": len(rules_list),
                    "n_transactions": len(txs)})


# ══════════════════════════════════════════════════════════════════
#  RECOMMEND
# ══════════════════════════════════════════════════════════════════
@app.route("/recommend")
def recommend():
    df_c = _load_clean()
    if df_c is None:
        flash("Vui lòng làm sạch dữ liệu trước.", "warn")
        return redirect(url_for("cleaning"))
    seg_filter = request.args.get("segment","all")
    txs    = build_transactions(filter_by_segment(df_c, seg_filter))
    df_enc = build_binary_matrix(txs)
    freq, _ = run_algorithm(df_enc, "fpgrowth", 0.04)
    rules_df = generate_rules(freq, 0.25, 1.0) if not freq.empty else pd.DataFrame()
    combos = build_combos(rules_df, seg_filter)
    return render_template("recommend.html",
        combos=combos, service_vi=SERVICE_VI,
        segments=SEGMENT_VI, seg_filter=seg_filter)


# ══════════════════════════════════════════════════════════════════
#  EXPORT
# ══════════════════════════════════════════════════════════════════
@app.route("/export/<what>")
def export(what):
    """what: raw | clean | rules | full_report"""
    fmt = request.args.get("fmt","csv")   # csv | excel

    if what == "raw":
        df = _load_raw()
        label = "raw_data"
    elif what == "clean":
        df = _load_clean()
        if df is None:
            flash("Chưa có dữ liệu sạch.", "error")
            return redirect(url_for("cleaning"))
        label = "clean_data"
    elif what == "rules":
        # Rebuild rules quickly with defaults
        df_c = _load_clean()
        if df_c is None:
            flash("Chưa có dữ liệu sạch.", "error")
            return redirect(url_for("rules"))
        txs    = build_transactions(df_c)
        df_enc = build_binary_matrix(txs)
        freq, _ = run_algorithm(df_enc, "apriori", 0.05)
        rules_df = generate_rules(freq, 0.3, 1.0) if not freq.empty else pd.DataFrame()
        if rules_df.empty:
            flash("Không có luật nào để xuất.", "warn")
            return redirect(url_for("rules"))
        # Beautify
        rules_df["antecedents"] = rules_df["antecedents"].apply(
            lambda x: " + ".join(SERVICE_VI.get(i,i) for i in list(x)))
        rules_df["consequents"] = rules_df["consequents"].apply(
            lambda x: " + ".join(SERVICE_VI.get(i,i) for i in list(x)))
        df = rules_df[["antecedents","consequents","support","confidence","lift"]]
        label = "association_rules"
    elif what == "full_report":
        df_c = _load_clean()
        if df_c is None:
            flash("Chưa có dữ liệu sạch.", "error")
            return redirect(url_for("cleaning"))
        txs    = build_transactions(df_c)
        df_enc = build_binary_matrix(txs)
        freq, _ = run_algorithm(df_enc, "apriori", 0.05)
        rules_df = generate_rules(freq, 0.3, 1.0) if not freq.empty else pd.DataFrame()
        if not rules_df.empty:
            rules_df["antecedents"] = rules_df["antecedents"].apply(
                lambda x:" + ".join(SERVICE_VI.get(i,i) for i in list(x)))
            rules_df["consequents"] = rules_df["consequents"].apply(
                lambda x:" + ".join(SERVICE_VI.get(i,i) for i in list(x)))
        freq_out = freq.copy() if not freq.empty else pd.DataFrame()
        if not freq_out.empty:
            freq_out["itemsets"] = freq_out["itemsets"].apply(
                lambda x:" + ".join(SERVICE_VI.get(i,i) for i in list(x)))

        buf = io.BytesIO()
        export_df_to_excel({
            "Dữ liệu sạch": df_c,
            "Tập phổ biến": freq_out,
            "Luật kết hợp": rules_df[["antecedents","consequents",
                                       "support","confidence","lift"]] if not rules_df.empty else pd.DataFrame(),
        }, "/tmp/full_report.xlsx")
        with open("/tmp/full_report.xlsx","rb") as f:
            buf.write(f.read())
        buf.seek(0)
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        return send_file(buf, as_attachment=True,
                         download_name=f"TravelMind_BaoCao_{ts}.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        flash("Loại xuất không hợp lệ.", "error")
        return redirect(url_for("index"))

    ts = datetime.now().strftime("%Y%m%d_%H%M")
    if fmt == "excel":
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False)
        buf.seek(0)
        return send_file(buf, as_attachment=True,
                         download_name=f"TravelMind_{label}_{ts}.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        buf = io.BytesIO()
        df.to_csv(buf, index=False, encoding="utf-8-sig")
        buf.seek(0)
        return send_file(buf, as_attachment=True,
                         download_name=f"TravelMind_{label}_{ts}.csv",
                         mimetype="text/csv")


# ══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=True, port=5000)
