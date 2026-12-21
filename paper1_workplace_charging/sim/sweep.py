"""Full factorial comparison. Run python sweep.py in sim/."""
import csv
import json
from itertools import product
from multiprocessing import Pool
import numpy as np
import wind_algorithms as w

POL = ['uncontrolled', 'sawec', 'ffactor', 'bingo', 'bingo_ff']
S = np.array(w.S_GRID[:5])
BUILD = [str(s) for s in S] + ['drift', 'naive', 'oracle']
SC = list(product([.04,.08,.12], [3.1,3.3,3.6]))
OUT = w.OUT
N = 300
Y = w.YEARS


def annual(args):
    p, weekend, size, demand = args
    return w.simulate_year(size, demand, p, weekend, detailed=True)


def prepare():
    jobs = list(product(POL, [False,True], S.tolist(), w.O_GRID))
    with Pool(5) as pool:
        data = np.array(pool.map(annual, jobs))
    assert np.allclose(data[:,0]+data[:,1], data[:,2]+data[:,3])
    assert (data[:,0] <= data[:,4]+1e-6).all()
    np.save(OUT/'annual.npy', data.reshape(5,2,len(S),len(w.O_GRID),5))


def interp(table, x):
    i = np.clip(np.searchsorted(w.O_GRID, x), 1, len(w.O_GRID)-1)
    grid = np.asarray(w.O_GRID)
    a = np.clip((x-grid[i-1])/(grid[i]-grid[i-1]),0,1)
    return table[:,i-1]*(1-a) + table[:,i]*a


def evaluate(data, paths, emp, stu, slope, export):
    actual = paths * max(0,1-slope*(stu-6))
    e, u, pv, g, need = data.transpose(2,0,1)
    net = emp*e + stu*u - export*pv - w.GRID_COST*g - w.opex(S[:,None])
    cash = interp(net, actual)
    delivered = interp(e,actual)
    requested = interp(need,actual)
    lag = np.full_like(actual,10.)
    lag[:,1:] = actual[:,:-1]
    drift = lag.copy()
    growth = .5
    for y in range(1,Y):
        if y > 1:
            growth = .5*(growth+actual[:,y-1]/np.maximum(actual[:,y-2],1e-9)-1)
        drift[:,y] *= 1+growth
    crf = w.DISC/(1-(1+w.DISC)**-5)
    df = (1+w.DISC)**-np.arange(Y,dtype=float)
    ii, jj = np.arange(N)[:,None], np.arange(Y)
    for b, name in enumerate(BUILD):
        if b < len(S):
            idx = np.full(actual.shape,b)
        else:
            forecast = dict(drift=drift, naive=lag, oracle=actual)[name]
            score = interp(net,forecast)-crf*w.capex(S[:,None,None])
            idx = np.zeros_like(actual,dtype=int)
            for y in range(Y):
                if y:
                    score[:,:,y][np.arange(len(S))[:,None]<idx[:,y-1]] = -np.inf
                idx[:,y] = score[:,:,y].argmax(axis=0)
        sel = idx, ii, jj
        costs = np.diff(w.capex(S[idx]),axis=1,prepend=0)
        assert (costs>=0).all()
        cum = np.cumsum((cash[sel]/(1+w.DISC)-costs)*df,axis=1)
        npv = cum[:,-1]
        # Last unrecovered year-end, with fractional recovery in the next year.
        last = np.where(cum<0,jj,-1).max(axis=1)
        prev = np.where(last<0,-costs[:,0],cum[np.arange(N),last])
        end = cum[np.arange(N),np.minimum(last+1,Y-1)]
        pb = last+1+(-prev)/np.maximum(end-prev,1e-10)
        med = np.median(np.where(npv<0,100,pb))
        lo,mid,hi = np.percentile(npv,[10,50,90])
        yield dict(build=name, p10=round(lo), npv=round(mid), p90=round(hi),
                   positive=round(float((npv>0).mean()),4),
                   payback=round(float(med),2) if med<=Y else '>15',
                   served=round(float(np.median(delivered[sel].sum(1)/requested[sel].sum(1))),4),
                   final_sockets=int(np.median(S[idx[:,-1]])))


def run():
    data = np.load(OUT/'annual.npy')
    rng = np.random.default_rng(2026)
    paths = np.array([w.adoption_path(rng) for _ in range(N)])
    rows = []
    for i, wk, emp, stu, (slope, export) in product(range(5),range(2),range(4,7),range(6,15,2),SC):
        for r in evaluate(data[i,wk], paths, emp, stu, slope, export):
            rows.append(dict(policy=POL[i], weekend=wk, employee=emp, student=stu,
                             slope=slope, export=export, **r))
    with (OUT/'sweep_all.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return rows


def summarize():
    import pandas as pd
    import matplotlib.pyplot as plt
    df = pd.read_csv(OUT/'sweep_all.csv')
    keys = ['policy','weekend','employee','student','build']
    sc = ['slope','export']
    assert len(df)==10800 and not df.duplicated(keys+sc).any()
    assert df.served.between(0,1).all()
    d = df[df.build!='oracle'].copy()
    d['regret'] = d.groupby(sc).npv.transform('max').clip(lower=0)-d.npv
    ranks = d.groupby(keys).agg(max_regret=('regret','max'), worst=('npv','min'),
                                median=('npv','median')).reset_index()
    central = d[(d.slope==.08)&(d.export==3.3)]
    best = central.loc[central.groupby('policy').npv.idxmax()]
    summary = dict(scenario_winners=d.loc[d.groupby(sc).npv.idxmax()].to_dict('records'),
                   central=best.to_dict('records'),
                   minimax=ranks.nsmallest(1,'max_regret').to_dict('records')[0],
                   maximin=ranks.nlargest(1,'worst').to_dict('records')[0])
    (OUT/'sweep_summary.json').write_text(json.dumps(summary,indent=2))
    fig, axes = plt.subplots(1,2,figsize=(11,4.7),layout='constrained')
    for slope, group in d[(d.export==3.3)&(d.weekend==1)].groupby('slope'):
        curve = group.groupby('student').npv.max()/1000
        axes[0].plot(curve.index,curve,marker='o',label=f'{slope:.0%} per rupee')
    axes[0].set(title='Best campus return at each price', xlabel='Student price (INR/kWh)',
                ylabel='Median 15-year NPV (thousand INR)',xticks=range(6,15,2))
    axes[0].legend(frameon=False)
    names = ['Solar only','Solar + alert','Grid backup + alert','Grid backup','Immediate']
    axes[1].barh(names,best.npv/1000,color=['#087d72','#087d72','#456395','#456395','#bb5537'])
    for i, row in enumerate(best.itertuples()):
        axes[1].text(max(row.npv/1000,0)+2,i,f'{row.served:.1%}',va='center')
    axes[1].set(title='Employee energy served (%) by policy',xlim=(-10,100),
                xlabel='Median 15-year NPV (thousand INR)')
    axes[1].invert_yaxis()
    axes[0].axhline(0,color='gray',lw=.7)
    axes[1].axvline(0,color='gray',lw=.7)
    fig.suptitle('Synthetic campus  |  Export credit INR 3.30/kWh  |  Right panel uses 8% demand loss per rupee')
    fig.savefig(OUT/'sweep_main_effects.png',dpi=170)


if __name__ == '__main__':
    prepare()
    run()
    summarize()
