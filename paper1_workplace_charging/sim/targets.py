"""Check the seven-year threshold on a fresh start-specific interpolation grid."""
from outlook import CASES,simulate
from wind_algorithms import OUT
import json
rows=[]
for n in [19,20,21,22,24,25,30]:
    r=simulate(CASES,start=n)
    rows.append(dict(initial=n,reference=r['results']['market_proxy'],
                     half_weekend=r['results']['quiet_weekends'],
                     sensitive=r['results']['price_sensitive']))
    print(n,[(v['by_seven'],v['median_discounted_recovery_year']) for v in list(rows[-1].values())[1:]])
(OUT/'targets.json').write_text(json.dumps(rows,indent=2))
