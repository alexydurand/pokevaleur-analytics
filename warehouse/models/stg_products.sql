{{ config(materialized="view") }}

select
    parse_filename(filename, true)::date as catalogue_date,
    idProduct as product_id,
    name,
    idCategory as category_id,
    categoryName as category,
    idExpansion as set_id,
    nullif(dateAdded, '0000-00-00 00:00:00')::timestamp::date as date_added
from read_parquet(
    [
        '{{ var("data") }}/archive/singles/*.parquet',
        '{{ var("data") }}/archive/nonsingles/*.parquet'
    ],
    filename = true
)
