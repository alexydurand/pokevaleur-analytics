select * exclude (category_id)
from {{ ref("stg_prices") }}
