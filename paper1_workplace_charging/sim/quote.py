"""Local tariff quote. All inputs in kWh per 15 minutes, employee priority."""
from pathlib import Path
import numpy as np
import math

def quote(table, capacity, surplus, demand, employee_solar_fraction):
    if not all(map(math.isfinite,(capacity,surplus,demand,employee_solar_fraction))):
        raise ValueError("invalid sensor value")
    if not (0<=employee_solar_fraction<=1 and 0<=capacity<=3.125 and min(surplus,demand)>=0):
        raise ValueError("outside model domain")
    employee=6-.5*employee_solar_fraction
    if capacity==0 or demand==0:
        return employee,None
    return employee,int(table[round(20*min(surplus,capacity)/capacity),
                              round(min(60,10*demand/capacity)),round(8*capacity)])

if __name__=='__main__':
    import time, json
    tables=np.load(Path(__file__).parent/'results/prices.npz')
    out={}
    for name in tables.files:
        table=tables[name]
        times=[]
        assert quote(table,0,0,1,0)==(6,None)
        for i in range(20100):
            args=(table,1.875,(i%21)/20*1.875,(i%60+1)*.08,(i%21)/20)
            start=time.perf_counter_ns()
            a,b=quote(*args)
            times.append(time.perf_counter_ns()-start)
            assert 5.5<=a<=6 and 6<=b<=14
        out[name]=[float(x) for x in np.percentile(times[100:],[50,95,99])/1000]
    print(json.dumps(out,indent=2))
