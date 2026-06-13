"""
mining_engine.py
Chạy Apriori và FP-Growth, so sánh hai thuật toán, tạo luật kết hợp.
"""
import time
import pandas as pd
from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules
from config import SERVICE_VI, COMBO_TEMPLATES


# ─── RUN ALGORITHMS ──────────────────────────────────────────────
def run_algorithm(df_enc: pd.DataFrame, algo: str,
                  min_support: float = 0.05) -> tuple[pd.DataFrame, float]:
    """
    algo: 'apriori' | 'fpgrowth'
    Returns: (frequent_itemsets_df, elapsed_seconds)
    """
    t0 = time.perf_counter()
    if algo == "fpgrowth":
        freq = fpgrowth(df_enc, min_support=min_support, use_colnames=True)
    else:
        freq = apriori(df_enc, min_support=min_support, use_colnames=True,
                       low_memory=False)
    elapsed = time.perf_counter() - t0
    if not freq.empty:
        freq["length"] = freq["itemsets"].apply(len)
        freq = freq.sort_values("support", ascending=False)
    return freq, round(elapsed, 4)


def run_both(df_enc: pd.DataFrame, min_support: float, min_confidence: float,
             min_lift: float = 1.0) -> dict:
    """Chạy cả hai thuật toán và trả về dict so sánh."""
    result = {}
    for algo in ("apriori", "fpgrowth"):
        freq, elapsed = run_algorithm(df_enc, algo, min_support)
        rules = generate_rules(freq, min_confidence, min_lift) if not freq.empty else pd.DataFrame()
        result[algo] = {
            "freq": freq,
            "rules": rules,
            "n_itemsets": len(freq),
            "n_rules": len(rules),
            "elapsed_ms": round(elapsed * 1000, 2),
        }
    return result


# ─── RULE GENERATION ─────────────────────────────────────────────
def generate_rules(freq: pd.DataFrame, min_conf: float = 0.3,
                   min_lift: float = 1.0) -> pd.DataFrame:
    if freq.empty or len(freq[freq["length"] > 1]) == 0:
        return pd.DataFrame()
    rules = association_rules(freq, metric="confidence", min_threshold=min_conf)
    rules = rules[rules["lift"] >= min_lift].copy()
    rules = rules.sort_values("lift", ascending=False)
    for col in ("support","confidence","lift"):
        rules[col] = rules[col].round(4)
    return rules


# ─── SERIALISE FOR JSON ──────────────────────────────────────────
def serialise_itemsets(freq: pd.DataFrame, top: int = 30) -> list:
    out = []
    for _, row in freq.head(top).iterrows():
        items = [SERVICE_VI.get(i, i) for i in list(row["itemsets"])]
        out.append({"items": items, "support": float(row["support"]),
                    "length": int(row["length"])})
    return out


def serialise_rules(rules: pd.DataFrame, top: int = 100) -> list:
    out = []
    if rules.empty:
        return out
    for _, row in rules.head(top).iterrows():
        ant_raw = list(row["antecedents"])
        con_raw = list(row["consequents"])
        out.append({
            "antecedents":     [SERVICE_VI.get(i, i) for i in ant_raw],
            "consequents":     [SERVICE_VI.get(i, i) for i in con_raw],
            "ant_raw":         ant_raw,
            "con_raw":         con_raw,
            "support":         float(row["support"]),
            "confidence":      float(row["confidence"]),
            "lift":            float(row["lift"]),
            "leverage":        float(row.get("leverage", 0)),
            "conviction":      float(row["conviction"]) if "conviction" in row and row["conviction"] < 1e9 else None,
        })
    return out


# ─── COMPARISON TABLE ────────────────────────────────────────────
def build_comparison(res: dict) -> dict:
    ap = res["apriori"]
    fp = res["fpgrowth"]
    return {
        "apriori_time":   ap["elapsed_ms"],
        "fpgrowth_time":  fp["elapsed_ms"],
        "apriori_itemsets": ap["n_itemsets"],
        "fpgrowth_itemsets":fp["n_itemsets"],
        "apriori_rules":  ap["n_rules"],
        "fpgrowth_rules": fp["n_rules"],
        "faster": "FP-Growth" if fp["elapsed_ms"] <= ap["elapsed_ms"] else "Apriori",
        "time_ratio": round(ap["elapsed_ms"] / max(fp["elapsed_ms"], 0.01), 2),
    }


# ─── COMBO BUILDER ───────────────────────────────────────────────
def build_combos(rules: pd.DataFrame, segment_filter: str = "all") -> list:
    combos = []
    for tpl in COMBO_TEMPLATES:
        if segment_filter not in ("all","") and tpl["segment"] != segment_filter:
            continue
        keys_set = set(tpl["keys"])
        best = {"support":0,"confidence":0,"lift":0}
        if not rules.empty:
            for _, r in rules.iterrows():
                union = set(r["antecedents"]) | set(r["consequents"])
                if len(union & keys_set) >= 2:
                    if r["lift"] > best["lift"]:
                        best = {"support":r["support"],"confidence":r["confidence"],"lift":r["lift"]}
        disc = round((1 - tpl["price"]/tpl["old_price"]) * 100)
        combos.append({
            **tpl,
            "services_display": [SERVICE_VI.get(k, k) for k in tpl["keys"]],
            "support_pct":  f"{best['support']*100:.1f}%" if best["lift"] else "–",
            "confidence_pct":f"{best['confidence']*100:.1f}%" if best["lift"] else "–",
            "lift_val":     f"{best['lift']:.2f}" if best["lift"] else "–",
            "discount_pct": disc,
        })
    return combos
