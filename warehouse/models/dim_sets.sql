select
    sets.set_id,
    names.name,
    names.language,
    names.tcgdex_id
from (select distinct set_id from {{ ref("dim_products") }} where set_id is not null) as sets
left join read_csv(
    '{{ var("data") }}/reference/set_names.csv',
    header = true,
    columns = {'set_id': 'BIGINT', 'name': 'VARCHAR', 'language': 'VARCHAR', 'tcgdex_id': 'VARCHAR'}
) as names using (set_id)
