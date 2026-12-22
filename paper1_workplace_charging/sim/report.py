import pandas as pd
d=pd.read_csv('results/dynamic.csv.gz')
d['profitable']=d.npv>0
assert (d.target-d.served).abs().max()<1e-6
assert len(d)==620*18*2
r=d.groupby(['size','model','plan','slope','export','weekend','target',d.seed.ge(200).rename('test')]).agg(
    payback=('discounted','median'),simple=('simple','median'),p10=('discounted',lambda s:s.quantile(.1)),
    p90=('discounted',lambda s:s.quantile(.9)),npv=('npv','median'),positive=('profitable','mean'),employee=('employee','median'),student=('student','median')).reset_index()
for col in ['payback','simple','p10','p90']:
    r.loc[r[col]>15,col]=99
r.to_csv('results/ranking.csv',index=False,float_format='%.4f')
for test in [False,True]:
 m=r.query('test==@test and slope==.08 and export==3.3 and target==.93 and weekend==1').sort_values('payback')
 for plan in ['6','solar_discount']:
    a=m[m.plan==plan]
    print(test,plan,a.drop_duplicates('model')[['model','size','payback','simple','npv','positive','employee','student']].round(2).head(12).to_string(index=False))
print(r.query("test and size==15 and plan=='solar_discount' and model=='fast_math'").round(2).to_string(index=False))
