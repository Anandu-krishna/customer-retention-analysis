-- One observation per buyer. LEAD runs BEFORE the cohort filter so
-- returning customers from the lookback period cannot re-enter as new.
WITH timeline AS (
 SELECT buyer, day, country, codes,
        ROW_NUMBER() OVER (PARTITION BY buyer ORDER BY day) AS visit,
        LEAD(day) OVER (PARTITION BY buyer ORDER BY day) AS next_visit
 FROM days
), firsts AS (
 SELECT buyer, substr(day,1,7) AS cohort,
        CASE WHEN country='United Kingdom' THEN 'UK' ELSE 'Other' END AS market,
        CAST(julianday(next_visit)-julianday(day) AS INTEGER) AS gap
 FROM timeline
 WHERE visit=1 AND day BETWEEN '2011-01-01' AND '2011-08-31'
)
SELECT cohort, market, count(*) AS buyers,
       sum(CASE WHEN gap BETWEEN 1 AND 7 THEN 1 ELSE 0 END) AS d7,
       sum(CASE WHEN gap BETWEEN 1 AND 14 THEN 1 ELSE 0 END) AS d14,
       sum(CASE WHEN gap BETWEEN 1 AND 30 THEN 1 ELSE 0 END) AS d30,
       sum(CASE WHEN gap BETWEEN 1 AND 60 THEN 1 ELSE 0 END) AS d60,
       sum(CASE WHEN gap BETWEEN 1 AND 90 THEN 1 ELSE 0 END) AS d90
FROM firsts GROUP BY cohort,market ORDER BY cohort,market;
