select price_date, product_id
from {{ ref("fct_prices") }}
group by all
having count(*) > 1
