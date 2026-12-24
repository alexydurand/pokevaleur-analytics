{{ config(materialized="view") }}

select
    parse_filename(filename, true)::date as price_date,
    idProduct as product_id,
    idCategory as category_id,
    -- Cardmarket writes a trend of 0 when it has none: all the averages are then empty.
    nullif(trend, 0) as trend,
    low,
    avg,
    avg1 as avg_1d,
    avg7 as avg_7d,
    avg30 as avg_30d,
    nullif("trend-holo", 0) as trend_holo,
    "low-holo" as low_holo,
    "avg-holo" as avg_holo,
    "avg1-holo" as avg_1d_holo,
    "avg7-holo" as avg_7d_holo,
    "avg30-holo" as avg_30d_holo
from read_parquet('{{ var("data") }}/archive/prices/*.parquet', filename = true)
