"""Offline by default. Optional separate chat-completions model roles."""
import argparse
import json
import os
import urllib.request
import numpy as np
import dynamic as d
import wind_algorithms as w

CONTEXT = {"national_FY26_E2W_retail_growth": .2181, "local_history": None,
           "units":"potential student visits per day at reference price",
           "horizon_years":15, "initial_assumption":10, "ceiling_assumption":80}
# Offline scenario proposals by the assistant, not fitted forecasts.
CASES = {"slow":[.08,1,.08], "market_proxy":[.2181,1,.08],
         "rapid":[.35,1,.08], "quiet_weekends":[.2181,.5,.08],
         "price_sensitive":[.2181,1,.12]}
PLAN = """Design charging growth stress tests. Return JSON object of 3-6 named
cases, each [growth, weekend multiplier, student demand loss per additional rupee].
Ranges [-.1,.5], [0,1.5], [.02,.15]. Include market_proxy [0.2181,1,0.08].
National sales are only a proxy. No other fields or code."""
ADVISE = """Advise a campus planner from these simulations. Return JSON with
exactly three short string fields: recommendation, risk, next_measurement.
Distinguish synthetic scenarios from observations. Do not set tariffs or authorize investment."""

def chat(role, task, payload):
    endpoint = os.environ[role+'_URL']
    if not endpoint.startswith(('https://','http://localhost:', 'http://127.0.0.1:')):
        raise ValueError('Use HTTPS or localhost')
    headers = {'Content-Type':'application/json'}
    if os.getenv(role+'_KEY'):
        headers['Authorization']='Bearer '+os.environ[role+'_KEY']
    body = dict(model=os.environ[role+'_MODEL'], messages=[
        dict(role='system',content=task),dict(role='user',content=json.dumps(payload))])
    req=urllib.request.Request(endpoint,json.dumps(body).encode(),headers)
    with urllib.request.urlopen(req,timeout=60) as res:
        return json.loads(json.load(res)['choices'][0]['message']['content'])

def validate(cases):
    if not isinstance(cases,dict) or not 3<=len(cases)<=6 or cases.get('market_proxy')!=CASES['market_proxy']:
        raise ValueError('Invalid cases or missing reference')
    for name,v in cases.items():
        if not name.isidentifier() or len(name)>40 or not isinstance(v,list) or len(v)!=3:
            raise ValueError('Bad scenario')
        if not all(type(a) in (int,float) and lo<=a<=hi
                   for a,lo,hi in zip(v,[-.1,0,.02],[.5,1.5,.15])):
            raise ValueError('Parameter out of range')

def simulate(cases,start=10.,ceiling=80.,paths=300, sockets=15, discount=.5, policy="fast_math", starts=(),
             target=.93, fixed_student=None, employee_only=False,
             student_kwh=1.05, annual_net=0., cost_reduction=0., long_stay=False, environment=d.env):
    validate(cases)
    if not 0<start<=ceiling:
        raise ValueError('Expected 0 < initial visits <= ceiling')
    table=np.load(w.OUT/'prices.npz')[policy]
    rng=np.random.default_rng(975)
    shocks=rng.normal(0,.06,(paths,14))
    weather=rng.integers(0,12,(paths,15))
    grid=np.unique(np.r_[np.linspace(0,ceiling,41),start])
    # Cache operating cash curves separately for working days and holidays.
    days=np.repeat(w.WEEKDAY,w.STEPS)
    curves={}
    fixed=[]
    employee=[]
    for i in range(12):
        cap,sun,base,e,g,need=environment(801+i,sockets,target=target)
        assert np.isclose(e/need,target)
        employee.append((e,6*e-discount*g,g))
        fixed.append(6*e-discount*g-3.3*g-8.5*(e-g)-w.opex(sockets))
        if long_stay:
            # Same daily energy, spread over a six-hour parking window.
            base=base.reshape(365,-1).sum(1)[:,None]*((w.t_grid>=9.5)& (w.t_grid<15.5))/24
            base=base.ravel()
        for wk,mask in enumerate([days,~days]):
            a=mask & (base>0) & (cap>0)
            c,s=cap[a],sun[a]
            x=np.unique(np.r_[grid,grid*1.5]) if wk else grid
            demand=x[:,None]*base[a]*(student_kwh/1.05)
            p=table[d.idx(c,s,demand)] if fixed_student is None else fixed_student
            for slope in {v[2] for v in cases.values()}:
                profit,energy=d.dispatch(p,c,s,demand,slope,3.3)
                assert (energy<=c+1e-8).all()
                curves[i,wk,slope]=x,profit.sum(1)
    results={}
    runs=[(k,start,v) for k,v in cases.items()]
    runs.extend((f"start_{n}",n,cases["market_proxy"]) for n in starts)
    for name,initial,(growth,mult,slope) in runs:
        visits=np.full((paths,15),float(initial))
        for t in range(14):
            visits[:,t+1]=np.minimum(ceiling,visits[:,t]*np.maximum(0,1+growth+shocks[:,t]))
        if employee_only:
            visits.fill(0)
        cash=np.array(fixed)[weather]
        cash[:,:7]+=annual_net
        for i in range(12):
            ix=weather==i
            for wk,factor in enumerate([1,mult]):
                cash[ix]+=np.interp(visits[ix]*factor,*curves[i,wk,slope])
        cum=np.cumsum(cash/(1+w.DISC)**np.arange(1,16),axis=1)-w.capex(sockets)+cost_reduction
        # Year-end recovery sustained to the end. Keep non-recoveries censored.
        recovery=1+np.max(np.where(cum<0,np.arange(1,16),0),axis=1)
        delivered,fees,solar=np.array(employee)[weather].transpose(2,0,1)
        df=(1+w.DISC)**-np.arange(1,16,dtype=float)
        pv_energy=delivered@df
        avg_price=(fees@df)/pv_energy
        # Additional net cash earned at year-end in years 1-7 only.
        factors=np.cumsum(df)[6]
        gaps=np.maximum(0,-cum[:,6:].min(1))
        results[name]=dict(
            gap_median=float(np.median(gaps)),
            gap_p90=float(np.quantile(gaps,.9)),
            seven_year_annual_net_median=float(np.median(gaps)/factors),
            seven_year_annual_net_p90=float(np.quantile(gaps,.9)/factors),
            employee_price=round(float(np.median(avg_price)),3),
            employee_solar_share=round(float(np.median(solar.sum(1)/delivered.sum(1))),4),
            campus_floor=round(float(np.median(avg_price-cum[:,-1]/pv_energy)),3),
            annual_savings_per_employee={str(home):round(float(np.median(
                (home*delivered-fees).mean(1)/25)),2) for home in [0,5,6,8]},median_potential_visits_y1_y5_y10_y15=np.round(
            np.median(visits,axis=0)[[0,4,9,14]],1).tolist(),
            median_NPV_INR=round(float(np.median(cum[:,-1]))),
            by_seven=int((recovery<=7).sum()),
            positive_paths=int((cum[:,-1]>0).sum()),
            median_discounted_recovery_year=next((y for y in range(1,16)
                if (recovery<=y).mean()>=.5),'>15'))
    return dict(paths=paths,initial=start,ceiling=ceiling,cases=cases,results=results)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--start',type=float,default=10)
    parser.add_argument('--ceiling',type=float,default=80)
    args=parser.parse_args()
    context=dict(CONTEXT,initial_assumption=args.start,ceiling_assumption=args.ceiling)
    cases=chat('FORECAST',PLAN,context) if args.live else CASES
    data=simulate(cases,args.start,args.ceiling)
    target=w.OUT/('live_outlook.json' if args.live else 'outlook.json')
    target.write_text(json.dumps(data,indent=2))
    if args.live:
        advice=chat('ADVISOR',ADVISE,data)
        if set(advice)!=set(['recommendation','risk','next_measurement']) or not all(
                isinstance(s,str) and len(s)<=1500 for s in advice.values()):
            raise ValueError('Invalid advice')
        data['advice']=advice
        target.write_text(json.dumps(data,indent=2))
    print(json.dumps(data,indent=2))
