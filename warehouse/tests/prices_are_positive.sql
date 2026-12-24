select *
from {{ ref("fct_prices") }}
where least(
    trend, low, avg, avg_1d, avg_7d, avg_30d,
    trend_holo, low_holo, avg_holo, avg_1d_holo, avg_7d_holo, avg_30d_holo
) <= 0
