"""15-minute price experiment. Run with OPENBLAS_NUM_THREADS=1 python dynamic.py."""
import json,time
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.neural_network import MLPRegressor
import wind_algorithms as w

P=np.arange(6,15)
# Language-model-authored quotes, rows = residual solar fraction bins,
# columns = potential demand / remaining socket energy bins. No online LLM.
QUOTES=np.array([[11,12,13,14],[10,11,12,14],[10,11,12,13],[9,10,11,13]])
def env(seed,sockets,attendance=1.,target=.93):
    rng=np.random.default_rng(seed)
    work=w.WEEKDAY[:,None]
    pv=np.maximum(0,w.make_weather(seed)*w.PV_PEAK*w.pv_shape-
                  w.LOAD*np.where(work,1,w.WEEKEND_LOAD_FACTOR))*w.DT
    # Allocate employees first, defer grid until the last feasible interval.
    users=rng.binomial(25,.9,365)*work[:,0]
    need=users*1.17
    rem=need*target
    emp=np.zeros_like(pv)
    for j,t in enumerate(w.t_grid):
        if 9<=t<17:
            cap=np.minimum(users,sockets)*.125
            emp[:,j]=np.minimum(np.minimum(rem,cap),np.maximum(pv[:,j],rem-cap*round((17-t)/.25-1)))
            rem-=emp[:,j]
    assert rem.max()<1e-6
    solar=np.maximum(pv-emp,0)
    # Whole sockets reserved, even for partial power.
    space=(sockets-np.ceil(np.maximum(0,emp/.125-1e-9)))*.125
    assert space.min()>=0
    residual=np.minimum(solar,space)
    # Student demand is flexible per-interval energy, no backlog.
    profile=np.maximum(0,1-abs(w.t_grid-12.5)/4)
    base=rng.lognormal(-.045,.3,(365,1))*profile/profile.sum()*1.05
    base*=np.where(work,1,attendance)
    return (space.ravel(),residual.ravel(),base.ravel(),emp.sum(),
            np.minimum(emp,pv).sum(),need.sum())

def features(cap,sun,demand):
    return np.column_stack((sun/np.maximum(cap,.001),demand/np.maximum(cap,.001),cap))

def state(x):
    return np.minimum(3,(x[:,0]*4).astype(int))*4+np.searchsorted([.5,1,1.5],x[:,1])

def dispatch(p,cap,sun,demand,slope,export):
    wanted=demand*np.clip(1-slope*(p-6),0,1)
    energy=np.minimum(wanted,np.where(p>8.5,cap,sun))
    green=np.minimum(energy,sun)
    return (p-8.5)*energy+(8.5-export)*green,energy

def train():
    rng=np.random.default_rng(123)
    xs=[]; ys=[]
    for seed in [11,12,13]:
        cap,sun,base,*_=env(seed,15)
        demand=base*rng.uniform(5,90,len(cap))
        keep=(cap>0)&(demand>0)
        xs.append(features(cap,sun,demand)[keep])
        ys.append(np.stack([dispatch(p,cap,sun,demand,.08,3.3)[0][keep] for p in P],1))
    x,y=np.vstack(xs),np.vstack(ys)
    # Counterfactual reward regression for each possible price
    tree=ExtraTreesRegressor(n_estimators=12,max_depth=10,random_state=0).fit(x,y)
    net=MLPRegressor(hidden_layer_sizes=(32,32),max_iter=125,random_state=0).fit(x,y)
    # One-step RL, bandit, simulated chosen reward only.
    q=np.zeros((16,len(P))); n=np.zeros_like(q)
    states=state(x)
    for epoch in range(12):
        for k in rng.permutation(len(x)):
            s=states[k]
            a=rng.integers(len(P)) if rng.random()<.25 else q[s].argmax()
            n[s,a]+=1
            q[s,a]+=(y[k,a]-q[s,a])/n[s,a]
    return tree,net,P[q.argmax(1)]

def quotes(x,models):
    tree,net,bandit=models
    f,z,c=x.T
    # F=1, x=1+f, r=1/2. Sum squared shifted amplitudes over 4 depths.
    weights=.25**np.arange(4)
    signal=sum(a*(1+f)**(-2*m) for m,a in enumerate(weights,1))/weights.sum()
    def price(v):
        return np.rint(np.clip(10+2*v+2*np.clip(z-1,0,1),6,14))
    payoff=np.stack([dispatch(p,c,f*c,z*c,.08,3.3)[0] for p in P])
    return {'fast_math':P[payoff.argmax(0)],'tier':np.where(f>.6,10,12),'reciprocal':price(1/(1+f)),
      'orders':price((signal-.25)/(1-.25)),'LLM_table':QUOTES.ravel()[state(x)],
      'bandit':bandit[state(x)],'trees':P[tree.predict(x).argmax(1)],
      'MLP':P[net.predict(x).argmax(1)]}

def table(models):
    # Precompute all policies on a common sensor grid.
    f,z,c=np.meshgrid(np.arange(21)/20,np.arange(61)/10,np.arange(26)*.125,indexing='ij')
    return {k:v.reshape(f.shape).astype(int) for k,v in quotes(np.column_stack([a.ravel() for a in (f,z,c)]),models).items()}

def idx(cap,sun,demand):
    div=np.maximum(cap,.001)
    return (np.rint(20*sun/div).astype(int),np.rint(np.minimum(60,10*demand/div)).astype(int),
            np.rint(cap*8).astype(int))

def test(tables,size,seed,slope=.08,export=3.3,weekend=1.,target=.93):
    cap,sun,base,emp,green,need=env(seed,size,weekend,target)
    # One adoption trajectory per independently generated year, repeated weather over horizon.
    path=w.adoption_path(np.random.default_rng(seed+1000))
    active=(base>0)
    cap,sun,base=cap[active],sun[active],base[active]
    demand=path[:,None]*base
    ix=idx(cap,sun,demand)
    prices={k:v[ix] for k,v in tables.items()}
    prices.update({str(p):p for p in P})
    # Exact myopic model uses assumed central response for every test scenario.
    scores=np.array([dispatch(p,cap,sun,demand,.08,3.3)[0] for p in P])
    prices['analytic']=P[scores.argmax(0)]
    for k,p in prices.items():
        m,e=dispatch(p,cap,sun,demand,slope,export)
        assert (e<=cap+1e-8).all()
        student=m.sum(axis=1)
        for plan in ['6','solar_discount']:
            rev=6*emp-(.5*green if plan!='6' else 0)
            cash=student+rev-export*green-8.5*(emp-green)-w.opex(size)
            npv,pb=w.finance(np.r_[w.capex(size),np.zeros(14)],cash)
            simple=np.cumsum(cash)-w.capex(size)
            a=np.flatnonzero(simple>=0)
            sp=a[0]+1-simple[a[0]]/cash[a[0]] if len(a) else 99
            yield [k,plan,size,seed,slope,export,weekend,target,emp/need,npv,
                   pb if np.isfinite(pb) else 99,sp,np.sum(e*p)/max(1,e.sum()),rev/emp]

def main():
    import pandas as pd
    tables=table(train())
    np.savez_compressed(w.OUT/'prices.npz',**tables)
    rows=[]
    for seed in range(100,130):
        for size in [10,15,20,25]:
            rows.extend(test(tables,size,seed))
    for seed in range(200,250):
        for size in [10,15,20,25]:
            rows.extend(test(tables,size,seed))
        for slope,export,weekend,target in [(.04,3.3,1,.93),(.12,3.3,1,.93),(.08,3.3,.5,.93),(.08,3.3,1,1),(.08,3.6,1,.93),(.08,3.1,1,.93)]:
            rows.extend(test(tables,15,seed,slope,export,weekend,target))
    df=pd.DataFrame(rows,columns='model plan size seed slope export weekend target served npv discounted simple student employee'.split())
    df.to_csv(w.OUT/'dynamic.csv.gz',index=False,float_format='%.6f',compression={'method':'gzip','mtime':0})
if __name__=='__main__':
    main()
