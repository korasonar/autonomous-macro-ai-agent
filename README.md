# Autonomous Multi-Source Macro & AI Operations Agent

End-to-end **Agentic AI Orchestrator** built on Python 3.11+ standard library that aggregates live telemetry from three independent production pipelines (`macro-liquidity-etl-warehouse`, `llm-structured-eval-pipeline`, and `rag-financial-docs-auditor`), synthesizes a deterministic daily risk briefing via Gemini 2.5 Flash (`temperature: 0.0`), and enforces automated cross-source numerical grounding before publishing.

## System Topology

```text
[macro-liquidity-etl-warehouse] ──┐
[llm-structured-eval-pipeline]  ──┼──► [context_aggregator.py] ──► [orchestrator_agent.py]
[rag-financial-docs-auditor]    ──┘                                         │
                                                                            ▼
[reports/daily_macro_briefing.md] ◄── [hallucination_guard.py] ◄── [Strict JSON Contract]
```

## Engineering Guardrails

1. **Cross-Repository Telemetry Ingestion:** Consumes live CSV outputs directly from upstream GitHub Actions pipelines without intermediate databases or external SDKs.
2. **Deterministic Synthesis (`temperature: 0.0`):** Enforces strict schema adherence and mandatory source attribution tags (`[MACRO-ETL]`, `[LLM-EVAL]`, `[RAG-AUDIT]`).
3. **Numerical Grounding Gate:** Verifies that every numeric figure emitted in the final executive briefing matches upstream ground-truth telemetry before committing artifacts.

## Latest Automated Output

Inspect the latest autonomous run in [`reports/daily_macro_briefing.md`](reports/daily_macro_briefing.md) and structured telemetry in [`reports/daily_macro_briefing.json`](reports/daily_macro_briefing.json).