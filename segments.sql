-- RFM snapshot. The middle spend cut is the median across this one-year population.
WITH rfm AS (
 SELECT buyer, cast(julianday('2011-11-30')-julianday(max(day)) as integer) recency,
        count(*) frequency, sum(gross) spend
 FROM days WHERE day BETWEEN '2010-12-01' AND '2011-11-30'
 GROUP BY buyer
), ranked AS (
 SELECT *, row_number() over (order by spend,buyer) rn, count(*) over () n FROM rfm
), labels AS (
 SELECT *, CASE
  WHEN recency>90 AND frequency>1 THEN 'Lapsed repeat'
  WHEN recency>90 THEN 'Lapsed single'
  WHEN frequency=1 THEN 'Recent single'
  ELSE 'Recent repeat' END AS segment,
  (SELECT avg(spend) FROM ranked WHERE rn IN ((n+1)/2,(n+2)/2)) AS midpoint
 FROM ranked
)
SELECT segment,count(*) buyers, sum(spend>=midpoint) higher_spend,
 round(avg(frequency),1) purchase_days,round(avg(spend),2) mean_spend,
 round(max(midpoint),2) median_cut
FROM labels GROUP BY segment ORDER BY segment;
