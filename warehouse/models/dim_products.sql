-- The last known version of each product, even if Cardmarket has removed it since.
with catalogue as (
    select * exclude (catalogue_date)
    from {{ ref("stg_products") }}
    qualify row_number() over (partition by product_id order by catalogue_date desc) = 1
),

-- Catalogues are published after the prices: a new product can have a price before a name.
not_in_catalogue as (
    select product_id, any_value(category_id) as category_id
    from {{ ref("stg_prices") }}
    where product_id not in (select product_id from catalogue)
    group by product_id
),

products as (
    select * from catalogue
    union all by name
    select * from not_in_catalogue
)

select
    product_id,
    name,
    if(category_id = 51, 'card', 'sealed') as product_type,
    category,
    set_id,
    date_added
from products
