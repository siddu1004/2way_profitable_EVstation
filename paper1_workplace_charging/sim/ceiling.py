"""Optimistic seven-year capital ceiling for the original 15-socket case."""
import numpy as np
from outlook import CASES, simulate, w, d

def margin(cost):
    # Maximize (price-cost)*(1-0.08*(price-6)) over the allowed price range.
    p=np.clip((6+1/.08+cost)/2,6,14)
    return (p-cost)*(1-.08*(p-6))

def run():
    rng=np.random.default_rng(975)
    shocks=rng.normal(0,.06,(300,14))
    weather=rng.integers(0,12,(300,15))
    visits=np.full((300,15),10.)
    for y in range(14):
        visits[:,y+1]=np.minimum(80,visits[:,y]*np.maximum(0,1+.2181+shocks[:,y]))
    fixed=[]; variable=[]
    for i in range(12):
        cap,sun,base,e,g,need=d.env(801+i,15,target=1)
        # Relax employee scheduling to a daily pooled energy limit.
        users=np.random.default_rng(801+i).binomial(25,.9,365)*w.WEEKDAY
        pv=w.make_weather(801+i)*w.PV_PEAK*w.pv_shape
        load=w.LOAD*np.where(w.WEEKDAY[:,None],1,w.WEEKEND_LOAD_FACTOR)
        mask=(w.t_grid>=9)&(w.t_grid<17)
        avail=np.minimum(np.maximum(pv-load,0),.5*np.minimum(users[:,None],15))
        upper=np.minimum(users*1.17,avail[:,mask].sum(1)*w.DT).sum()
        assert np.isclose(e,(users*1.17).sum()) and upper>=g-1e-6
        g=upper
        assert np.isclose(e,need)
        fixed.append(5.5*g+6*(e-g)-3.3*g-8.5*(e-g)-w.opex(15))
        # Give students unlimited capacity and the best unit cost available
        # anywhere that day, even if employees already used the solar.
        sunny=(pv>load).any(axis=1)
        variable.append(base.reshape(365,-1).sum(1)@np.where(sunny,margin(3.3),margin(8.5)))
    cash=np.array(fixed)[weather]+visits*np.array(variable)[weather]
    limit=cash[:,:7]@(1+w.DISC)**-np.arange(1,8,dtype=float)
    print('Optimistic capital ceiling, median / max:',np.median(limit),limit.max())
    print('Paths able to cover capital at this bound:',sum(limit>=w.capex(15)))
    ref=simulate(CASES,target=1)['results']['market_proxy']
    for k in ['gap_median','gap_p90']:
        print(k,'baseline affordable capital:',w.capex(15)-ref[k])
    assert np.median(limit)>=w.capex(15)-ref['gap_median']
if __name__=='__main__':
    run()
