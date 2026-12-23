# Walkthrough practice

Use these prompts to explain the work in your own words. Start by opening the dashboard, sql/clean.sql, sql/answers.sql and the CFO memo.

## The 20-minute route

| Time | Demonstration |
|---|---|
| 0–2 min | State the decision. Contrast the ₹21.52 night loss with ₹97.17 daytime contribution. |
| 2–6 min | Show the UTC conversion, city lookup, event uniqueness check and refund suffix. |
| 6–10 min | Trace one night order through the cost sheet. Explain the 896-row operating calendar and the difference between variable and allocated margin. |
| 10–15 min | Show how non-buyers enter the experiment, the assignment checks, weekly fade and the uncertainty around conversion. |
| 15–18 min | Filter to Hyderabad, inspect a store, and change week or arm. Reset and open Q12. |
| 18–20 min | Cover limitations, the daytime halo check, forecast assumptions and the next decision. |

## Three short explanations to rehearse

### Why normalize before deduplication?

The file contains 340,249 events. A full-row comparison removes only 1,133 copies. Some duplicates represent the same local instant as a UTC string and use a different city label. Convert Z timestamps to IST, take city from store ID and compare normalized rows. That removes 3,702 duplicates. All 336,547 remaining event IDs are unique. Refunds carry a separate -R suffix. Link them back only after deduplicating refund events. Excluding tests, cancellations and refund events leaves 316,981 deliveries.

### Why is a night order losing money?

Each night order earns ₹102.13 on goods after discount and ₹11.58 in delivery fees on average. After ₹58 for the rider and ₹7 for packaging, ₹48.71 remains. The full calendar costs 16 × 56 × ₹2,300, or ₹20,60,800. That is ₹70.23 per night order. Subtracting it gives −₹21.52. Every scheduled night had deliveries, verified by the calendar. Charging only nights with orders would be unsafe for a future data refresh.

### Why might the experiment be misleading?

All 42,000 assigned customers enter the comparison. Free delivery increased frequency by 14.85%, but conversion moved only 0.35 percentage points and its interval includes zero. Week eight showed almost no lift. Shared riders and stores can spread congestion between arms. A user who orders more also absorbs more fixed cost. At unchanged staffing, variable CM per assigned user is the useful pricing measure. It fell ₹12.48. Use a randomized store-by-time switchback as a follow-up.

## Questions worth practicing

- Why does a high night repeat rate fail to prove habit formation? It conditions on trying nights and lacks a counterfactual.
- Why is conditional AOV a ratio? The number of orders is affected by treatment. Estimate the ratio using all assigned users, clustering baskets within each customer.
- What could change the recommendation? A pricing test that produces positive incremental contribution with an interval above zero and covers local fixed costs without harming service.
- Why does the forecast stay flat? The latest week narrowly beat the three-week mean on four rolling origins. The range is a scenario using the largest weekly swing. It offers no guaranteed coverage.
- Which AI suggestion needed correction? Direct refund ID matching fails. The raw refund ID adds -R. Check the corrected join against all 10,005 records.
