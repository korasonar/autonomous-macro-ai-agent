import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from context_aggregator import collect_ecosystem_state
from hallucination_guard import verify_briefing

GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash"]


def build_agent_prompt(state: dict[str, Any]) -> str:
    return (
        "You are an Autonomous Quantitative & AI Operations Orchestrator.\n"
        "Synthesize the live upstream telemetry JSON below into a strict JSON executive risk briefing.\n"
        "Rules:\n"
        "1. Return ONLY valid raw JSON (no markdown fences, no commentary).\n"
        "2. Required keys: risk_regime, dca_execution_stance, executive_thesis, cited_signals.\n"
        "3. risk_regime MUST be one of: RISK_ON, RISK_OFF, DEFENSIVE_NEUTRAL.\n"
        "4. dca_execution_stance MUST be one of: STANDARD_ALLOCATION, STAGGERED_LIMIT.\n"
        "5. Every numeric figure used MUST match the upstream JSON values verbatim. Do NOT compute new numbers.\n"
        "6. Each item in cited_signals must be a concise string ending with [MACRO-ETL], [LLM-EVAL], or [RAG-AUDIT].\n\n"
        f"UPSTREAM_TELEMETRY:\n{json.dumps(state, indent=2)}\n"
    )


def invoke_llm_or_deterministic_fallback(state: dict[str, Any], api_key: str) -> tuple[dict[str, Any], str]:
    if api_key:
        prompt = build_agent_prompt(state)
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 350},
        }
        data = json.dumps(payload).encode("utf-8")
        for model in GEMINI_MODELS:
            endpoint = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={api_key}"
            )
            req = urllib.request.Request(
                endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                raw = body["candidates"][0]["content"]["parts"][0]["text"].strip()
                cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
                return json.loads(cleaned), f"LIVE_ORCHESTRATOR:{model}"
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    continue
                raise

    macro = state["macro"]
    llm_eval = state["llm_eval"]
    rag = state["rag_audit"]
    regime = "DEFENSIVE_NEUTRAL" if macro["liquidity_regime"] != "LIQUIDITY_EXPANSION" else "RISK_ON"
    dca = "STANDARD_ALLOCATION" if regime == "RISK_ON" else "STAGGERED_LIMIT"

    fallback_briefing = {
        "risk_regime": regime,
        "dca_execution_stance": dca,
        "executive_thesis": (
            f"Macro liquidity sits in {macro['liquidity_regime']} with Fed Funds at {macro['fed_funds_rate_pct']}% "
            f"and USD Index at {macro['usd_broad_index']}, while upstream AI pipelines maintain full schema and RAG integrity."
        ),
        "cited_signals": [
            f"Fed Funds Rate holding at {macro['fed_funds_rate_pct']}% with USD Index at {macro['usd_broad_index']} [MACRO-ETL]",
            f"Live extraction pipeline achieved {llm_eval['schema_pass_rate_pct']}% schema compliance across {llm_eval['total_audited']} audits [LLM-EVAL]",
            f"Grounded RAG auditor verified {rag['faithfulness_pass_rate_pct']}% faithfulness across {rag['queries_evaluated']} test queries [RAG-AUDIT]",
        ],
    }
    return fallback_briefing, "OFFLINE_DETERMINISTIC_SYNTHESIS"


def render_markdown(briefing: dict[str, Any], engine: str, run_ts: str, state: dict[str, Any]) -> str:
    signals_md = "\n".join(f"- {s}" for s in briefing["cited_signals"])
    return (
        "# Autonomous Daily Macro & AI Ops Briefing\n\n"
        f"- **Generated (UTC):** `{run_ts}`\n"
        f"- **Orchestration Engine:** `{engine}`\n"
        f"- **Active Upstream Feeds:** `{', '.join(state['sources_online'])}`\n"
        f"- **Macro Risk Regime:** **{briefing['risk_regime']}**\n"
        f"- **DCA Execution Stance:** **{briefing['dca_execution_stance']}**\n\n"
        "## Executive Thesis\n\n"
        f"{briefing['executive_thesis']}\n\n"
        "## Verified Cross-Pipeline Signals\n\n"
        f"{signals_md}\n"
    )


def main() -> None:
    base_dir = Path(__file__).resolve().parent.parent
    reports_dir = base_dir / "reports"
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    state = collect_ecosystem_state()
    briefing, engine = invoke_llm_or_deterministic_fallback(state, api_key)
    verify_briefing(briefing, state)

    payload_out = {
        "generated_at_utc": run_ts,
        "engine": engine,
        "upstream_sources": state["sources_online"],
        "briefing": briefing,
    }
    (reports_dir / "daily_macro_briefing.json").write_text(
        json.dumps(payload_out, indent=2), encoding="utf-8"
    )
    (reports_dir / "daily_macro_briefing.md").write_text(
        render_markdown(briefing, engine, run_ts, state), encoding="utf-8"
    )
    print(f"Orchestration complete ({engine}): regime={briefing['risk_regime']} | guard=PASSED")


if __name__ == "__main__":
    main()