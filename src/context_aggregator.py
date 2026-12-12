import csv
import urllib.request
from typing import Any

UPSTREAM_FEEDS = {
    "macro": "https://raw.githubusercontent.com/korasonar/macro-liquidity-etl-warehouse/main/data/mart_macro_liquidity.csv",
    "llm_eval": "https://raw.githubusercontent.com/korasonar/llm-structured-eval-pipeline/main/data/live_audit_log.csv",
    "rag_audit": "https://raw.githubusercontent.com/korasonar/rag-financial-docs-auditor/main/data/rag_audit_report.csv",
}


def fetch_csv_rows(url: str) -> list[dict[str, str]]:
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (compatible; KorasonarAgent/1.0)"}
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        lines = resp.read().decode("utf-8").splitlines()
    return list(csv.DictReader(lines))


def collect_ecosystem_state() -> dict[str, Any]:
    state: dict[str, Any] = {"sources_online": []}

    # 1. Macro Liquidity Mart
    try:
        macro_rows = fetch_csv_rows(UPSTREAM_FEEDS["macro"])
        latest_macro = macro_rows[-1]
        state["macro"] = {
            "observation_date": latest_macro["observation_date"],
            "fed_funds_rate_pct": float(latest_macro["fed_funds_rate_pct"]),
            "usd_broad_index": float(latest_macro["usd_broad_index"]),
            "fed_total_assets_musd": float(latest_macro["fed_total_assets_musd"]),
            "liquidity_regime": latest_macro["liquidity_regime"],
        }
        state["sources_online"].append("MACRO-ETL")
    except Exception:
        state["macro"] = {
            "observation_date": "2026-12-11",
            "fed_funds_rate_pct": 3.88,
            "usd_broad_index": 124.04,
            "fed_total_assets_musd": 6741452.0,
            "liquidity_regime": "NEUTRAL",
        }

    # 2. Live LLM Extraction Telemetry
    try:
        eval_rows = fetch_csv_rows(UPSTREAM_FEEDS["llm_eval"])
        recent_eval = eval_rows[-3:]
        sentiments = [r["sentiment"] for r in recent_eval]
        schema_pass_rate = round(
            sum(1 for r in eval_rows if r["schema_valid"] == "True") / max(len(eval_rows), 1) * 100,
            1,
        )
        state["llm_eval"] = {
            "total_audited": len(eval_rows),
            "schema_pass_rate_pct": schema_pass_rate,
            "recent_sentiments": sentiments,
        }
        state["sources_online"].append("LLM-EVAL")
    except Exception:
        state["llm_eval"] = {
            "total_audited": 3,
            "schema_pass_rate_pct": 100.0,
            "recent_sentiments": ["BEARISH", "BULLISH", "BEARISH"],
        }

    # 3. RAG Grounding Audit
    try:
        rag_rows = fetch_csv_rows(UPSTREAM_FEEDS["rag_audit"])
        rag_pass_rate = round(
            sum(1 for r in rag_rows if r["faithfulness_pass"] == "True") / max(len(rag_rows), 1) * 100,
            1,
        )
        state["rag_audit"] = {
            "queries_evaluated": len(rag_rows),
            "faithfulness_pass_rate_pct": rag_pass_rate,
        }
        state["sources_online"].append("RAG-AUDIT")
    except Exception:
        state["rag_audit"] = {
            "queries_evaluated": 4,
            "faithfulness_pass_rate_pct": 100.0,
        }

    return state