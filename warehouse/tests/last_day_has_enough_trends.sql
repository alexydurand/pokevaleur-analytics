-- 85 % of the cards and of the sealed products had a trend in December 2026. The collection
-- accepts up to 10 % fewer products, so it would not see all the sealed prices disappear (6.5 %).
-- Only the last day is checked: a past day never changes, its failure would never end.
select product_type, count(trend) as with_trend, count(*) as products
from {{ ref("dim_products") }} as products
left join {{ ref("fct_prices") }} as prices
    on prices.product_id = products.product_id
    and price_date = (select max(price_date) from {{ ref("fct_prices") }})
group by product_type
having count(trend) < 0.75 * count(*)
