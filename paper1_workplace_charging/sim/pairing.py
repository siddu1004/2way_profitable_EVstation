"""Replay actual language model selections against shared synthetic paths."""
import json
from pathlib import Path
from outlook import simulate, CASES
from wind_algorithms import OUT

# (forecast, advisor) -> (sockets, solar discount, policy)
pairs={('sol','sol'):(10,0,'fast_math'),('luna','sol'):(9,0,'tier'),
       ('sol','luna'):(15,.5,'fast_math'),('luna','luna'):(15,.5,'tier')}

def run():
    proposals=json.loads(Path(__file__).with_name('live_cases.json').read_text())
    prior={k:simulate(v)['results'] for k,v in proposals.items()}
    configs=set(pairs.values())|{(s,b,p) for s in (8,9,10,12,15)
            for b in (0,.5) for p in ('fast_math','tier','bandit')}
    scores=[]
    for s,b,p in sorted(configs):
        r=simulate(CASES,sockets=s,discount=b,policy=p,starts=range(11,41))['results']
        ref=r['market_proxy']
        first=next((i for i in range(11,41) if r[f'start_{i}']['by_seven']>=150),None)
        scores.append(dict(sockets=s,discount=b,policy=p,
            pairs=['/'.join(k) for k,v in pairs.items() if v==(s,b,p)],
            reference=ref, first_start_for_seven=first,
            seven_successes_at_threshold=r[f'start_{first}']['by_seven'] if first else None,
            stress_NPV={k:r[k]['median_NPV_INR'] for k in CASES}))
    result={'forecast_inputs_to_advisors':prior,'comparison':scores}
    (OUT/'pairs.json').write_text(json.dumps(result,indent=2))
    for row in scores:
        print(row['pairs'],row['sockets'],row['discount'],row['policy'],
              row['reference']['median_discounted_recovery_year'],
              row['reference']['median_NPV_INR'],row['first_start_for_seven'])
if __name__=='__main__':
    run()
