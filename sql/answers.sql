-- Q1 | Clean delivered orders across 16 weeks
SELECT count(*) AS delivered FROM delivered;

-- Q2 | Net GMV by city, ranked in INR
SELECT city, sum(gmv-refund) AS net_gmv
FROM fact GROUP BY city ORDER BY net_gmv DESC;

-- Q3 | Night share of orders (%)
SELECT 100.0*avg((band='Night')::INT) AS pct FROM fact;

-- Q4 | Average basket in INR
SELECT band, avg(gmv) AS aov FROM fact
GROUP BY band ORDER BY band DESC;

-- Q5 | Delivered within promise (%)
SELECT band, 100.0*avg(on_time) AS pct FROM fact
GROUP BY band ORDER BY band DESC;

-- Q6 | Fully loaded contribution per order in INR
SELECT band, avg(cm) AS cm_order FROM fact
GROUP BY band ORDER BY band DESC;

-- Q7 | Lowest night contribution per order in INR
SELECT city, avg(cm) AS cm_order FROM fact WHERE band='Night'
GROUP BY city ORDER BY cm_order LIMIT 1;

-- Q8 | Repeat among night buyers (%)
SELECT 100.0*avg((nights>=2)::INT) AS pct
FROM users WHERE nights>=1;

-- Q9 | Refunded share of GMV (%)
SELECT band, 100.0*sum(refund)/sum(gmv) AS pct FROM fact
GROUP BY band ORDER BY band DESC;

-- Q10 | Duplicate event rows removed
SELECT (SELECT count(*) FROM raw) - count(*) AS removed FROM events;

-- Q11 | UTC stamps before cleaning
SELECT count(*) AS utc_rows FROM raw WHERE ends_with(created_at,'Z');

-- Q12 | Night orders per assigned user and relative lift
WITH arms AS (
  SELECT avg(nights) FILTER (experiment_group='free_delivery') AS f,
         avg(nights) FILTER (experiment_group='control') AS c FROM users
)
SELECT f, c, 100*(f/c-1) AS lift_pct FROM arms;
