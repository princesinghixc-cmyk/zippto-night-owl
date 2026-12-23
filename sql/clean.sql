-- DuckDB. build.py binds the input files as raw, stores, customers, riders,
-- assignment, rider_rates and costs. Raw timestamps stay text through the audit.
CREATE TABLE normalized AS
SELECT r.* EXCLUDE (city, created_at, source_system),
       s.city,
       CASE WHEN ends_with(created_at, 'Z')
            THEN CAST(left(created_at,19) AS TIMESTAMP) + INTERVAL '330 minutes'
            ELSE CAST(created_at AS TIMESTAMP) END AS ist
FROM raw r LEFT JOIN stores s USING (store_id);

-- All variants must agree after normalization. build.py asserts key uniqueness.
CREATE TABLE events AS SELECT DISTINCT * FROM normalized;
CREATE TABLE live AS SELECT * FROM events WHERE NOT is_test;
CREATE TABLE refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id, -sum(gmv) AS refund
FROM live WHERE status = 'REFUNDED' GROUP BY 1;

CREATE TABLE delivered AS
SELECT e.*, coalesce(refund,0) AS refund, hour(ist) AS hr,
       CASE WHEN hour(ist)<4 THEN 'Night' ELSE 'Day' END AS band,
       CAST(ist AS DATE) AS dt,
       CAST(delivered_minutes<=promised_minutes AS INT) AS on_time
FROM live e LEFT JOIN refunds USING (order_id) WHERE status='DELIVERED';

CREATE TABLE launch AS
SELECT d.*, experiment_group,
       1 + date_diff('week', DATE '2026-09-28',dt) AS wk,
       (gmv-discount)*gross_margin_on_goods + delivery_fee AS revenue,
       rider_cost_per_order AS rider, packaging_cost_per_order AS pack
FROM delivered d JOIN assignment USING (customer_id)
JOIN rider_rates ON hr = rider_rates.hour CROSS JOIN costs
WHERE ist >= TIMESTAMP '2026-09-28 00:00:00';

-- Explicit operating calendar, including days without any transactions.
CREATE TABLE calendar AS
WITH volume AS (
    SELECT store_id, dt, count(*) AS n FROM launch WHERE band='Night' GROUP BY 1,2
)
SELECT s.city, s.store_id, dates.d::DATE AS dt, coalesce(v.n,0) AS n,
       night_store_cost_per_store_per_night_inr AS spend,
       1 + date_diff('week', DATE '2026-09-28', dates.d::DATE) AS wk
FROM stores s CROSS JOIN costs
CROSS JOIN generate_series(DATE '2026-09-28',DATE '2026-11-22',INTERVAL '1 day') AS dates(d)
LEFT JOIN volume v ON v.store_id=s.store_id AND v.dt=dates.d
WHERE s.night_enabled;

-- Occupied nights split their own bill equally. Pool any idle bills over that
-- city's night orders in that week. The calendar total is checked independently.
CREATE TABLE fact AS
WITH pool AS (
    SELECT city, wk, sum(CASE WHEN n=0 THEN spend ELSE 0 END)/nullif(sum(n),0) AS idle
    FROM calendar GROUP BY 1,2
), allocated AS (
    SELECT l.*, CASE WHEN band='Night' THEN c.spend / c.n + p.idle ELSE 0 END AS fixed
    FROM launch l LEFT JOIN calendar c USING(store_id,dt,city,wk)
    LEFT JOIN pool p USING(city,wk)
)
SELECT *, revenue-rider-pack AS variable_cm, revenue-rider-pack-fixed AS cm FROM allocated;

CREATE TABLE economics AS
SELECT coalesce(city,'All') AS city, band, count(*) AS orders, sum(gmv) AS gmv,
       sum(discount) AS discount, sum(delivery_fee) AS fee, sum(refund) AS refund,
       sum(gmv-refund) AS net_gmv, sum(revenue) AS revenue, sum(rider) AS rider,
       sum(pack) AS pack, sum(fixed) AS fixed, sum(cm) AS cm, avg(cm) AS cm_order,
       sum(on_time) AS on_time
FROM fact GROUP BY GROUPING SETS ((city,band),(band)) ORDER BY city,band;

-- One row per randomized user, including those without any purchases.
CREATE TABLE users AS
WITH counts AS (
    SELECT customer_id, count(*) FILTER (band='Night') AS nights,
           count(*) FILTER (band='Day') AS days,
           sum(gmv) FILTER (band='Night') AS basket,
           sum(cm) FILTER (band='Night') AS profit,
           sum(variable_cm) FILTER (band='Night') AS variable_profit,
           sum(variable_cm) FILTER (band='Day') AS daytime_profit
    FROM fact GROUP BY 1
), baseline AS (
    SELECT customer_id, count(*) AS pre FROM delivered WHERE dt < DATE '2026-09-28' GROUP BY 1
)
SELECT a.customer_id, a.experiment_group, c.city, coalesce(pre,0) AS pre,
       coalesce(nights,0) AS nights, coalesce(days,0) AS days, coalesce(basket,0) AS basket,
       coalesce(profit,0) AS profit, coalesce(variable_profit,0) AS variable_profit,
       coalesce(daytime_profit,0) AS daytime_profit
FROM assignment a JOIN customers c USING(customer_id)
LEFT JOIN counts USING(customer_id) LEFT JOIN baseline USING(customer_id)
ORDER BY a.customer_id;
