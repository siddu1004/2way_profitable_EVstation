"""Fixed employee bookings. Optimistic divisible student requests. INR, kWh."""
import json
import numpy as np
from outlook import w, d, CASES, simulate

def booked(seed, sockets, rate):
    _,_,base,_,_,need=d.env(seed,15,target=1)
    n=np.random.default_rng(seed).binomial(25,.9,365)*w.WEEKDAY
    steps={.5:10,.9:6}[rate]
    count=32//steps
    assert count*sockets>=25
    emp=np.zeros((365,w.STEPS))
    free=np.full_like(emp,sockets)
    for j in sorted(range(count),key=lambda j:abs(j-(count-1)/2)):
        k=5+j*steps
        users=np.minimum(n,sockets)
        n-=users
        profile=np.clip(1.17-np.arange(steps)*rate*.25,0,rate*.25)
        emp[:,k:k+steps]=users[:,None]*profile
        free[:,k:k+steps]-=users[:,None]
    assert np.isclose(emp.sum(),need) and not n.any()
    load=w.LOAD*np.where(w.WEEKDAY[:,None],1,w.WEEKEND_LOAD_FACTOR)
    pv=np.maximum(0,w.make_weather(seed)*w.PV_PEAK*w.pv_shape-load)*.25
    # Student chargers retain original 0.5 kW. Whole points occupied during handoff.
    cap=free*.125
    sun=np.minimum(cap,np.maximum(0,pv-emp))
    return cap.ravel(),sun.ravel(),base,need,np.minimum(pv,emp).sum(),need

def compare():
    out=[]
    for s,rate in [(5,.9),(6,.9),(7,.9),(8,.9),(9,.5),(12,.5),(15,.5)]:
        def adapter(seed,sockets,target):
            assert target==1
            return booked(seed,sockets,rate)
        r=simulate(CASES,sockets=s,target=1,cost_reduction=w.capex(s)-50000,
                   environment=adapter)['results']
        if s==15:
            for amount in [30000,35000]:
                detail=simulate(CASES,sockets=s,target=1,cost_reduction=w.capex(s)-amount,
                                environment=adapter)['results']
                print(amount,[(key,val['median_discounted_recovery_year'],val['by_seven']) for key,val in detail.items()])
                (w.OUT/f'reuse_{amount}.json').write_text(json.dumps(detail,indent=2))
        v=r['market_proxy']
        out.append(dict(points=s,kW=rate,pro_only=s*5499,
            partial_new=s*(5499+5388+5*166),year_at_50k=v['median_discounted_recovery_year'],
            recovered_by_7_at_50k=v['by_seven'],median_NPV=v['median_NPV_INR'],
            seven_year_budget_at_median=round(50000-v['gap_median']) if v['gap_median']>0 else '>=50000',
            seven_year_budget_at_90pct=round(50000-v['gap_p90']) if v['gap_p90']>0 else '>=50000'))
        print(out[-1],flush=True)
    (w.OUT/'retrofit.json').write_text(json.dumps(out,indent=2))

if __name__=='__main__':
    compare()
