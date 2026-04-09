-- Daily document volume over the last 540 days
--
-- Note: [created_date:ist] is Sisense/Periscope timezone syntax.
-- Replace with your equivalent date truncation:
--   BigQuery/Snowflake: DATE(created_date AT TIME ZONE 'America/Los_Angeles')
--   PostgreSQL:         (created_date AT TIME ZONE 'America/Los_Angeles')::date
--   Redshift:           CONVERT_TIMEZONE('UTC', 'America/Los_Angeles', created_date)::date

SELECT
    [created_date:ist]::date AS ds,
    COUNT(*)                 AS y

FROM documents

WHERE created_date >= CURRENT_DATE - INTERVAL '540 days'
  AND channel NOT IN (3, 4, 8, 11)   -- exclude non-standard intake channels
  AND status != 4                     -- exclude voided / cancelled documents

GROUP BY 1
ORDER BY 1 DESC
