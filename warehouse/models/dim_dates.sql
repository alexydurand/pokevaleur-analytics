-- One row per calendar day: a day without a file is shown as missing, never filled in.
with price_days as (
    select distinct price_date as day from {{ ref("fct_prices") }}
),

catalogue_days as (
    select distinct catalogue_date as day from {{ ref("stg_products") }}
),

all_days as (
    select * from price_days
    union
    select * from catalogue_days
),

calendar as (
    select unnest(generate_series(min(day), max(day), interval 1 day))::date as day
    from all_days
)

select
    day,
    day in (select day from price_days) as has_prices,
    day in (select day from catalogue_days) as has_catalogue
from calendar
