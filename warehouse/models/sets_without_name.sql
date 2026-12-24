select
    set_id,
    count(*) as products,
    count(*) filter (product_type = 'sealed') as sealed_products,
    max(products.date_added) as last_added,
    -- The name of a booster often contains the name of the set.
    coalesce(min(products.name) filter (category = 'Pokémon Booster'), min(products.name)) as example
from {{ ref("dim_products") }} as products
join {{ ref("dim_sets") }} as sets using (set_id)
where sets.name is null
group by set_id
order by products desc
