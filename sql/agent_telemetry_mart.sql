-- BigQuery SQL: Autonomous Agent Risk Regime & Grounding Observability
SELECT
  DATE(TIMESTAMP(generated_at_utc)) AS briefing_date,
  engine,
  JSON_VALUE(briefing, '$.risk_regime') AS risk_regime,
  JSON_VALUE(briefing, '$.dca_execution_stance') AS dca_stance,
  ARRAY_LENGTH(JSON_QUERY_ARRAY(briefing, '$.cited_signals')) AS verified_signal_count
FROM
  `ai_ops.daily_macro_briefings`
ORDER BY
  briefing_date DESC;