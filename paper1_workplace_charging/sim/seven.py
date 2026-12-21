import json
from outlook import simulate, CASES,w
def run():
    results={}
    def test(name,**kw):
        r=simulate(CASES,target=1,**kw)['results']
        results[name]=r
        v=r['market_proxy']
        print(name,*(round(v[k],2) if isinstance(v[k],float) else v[k] for k in
            ['median_discounted_recovery_year','by_seven','gap_median','seven_year_annual_net_median','seven_year_annual_net_p90']),flush=True)
    for k in [1.05,1.8,2.1,2.3,2.4,2.5,2.6,2.8]:
        test(str(k),student_kwh=k,long_stay=True)
    test('baseline')
    test('combined',student_kwh=2.1,long_stay=True,annual_net=4800)
    test('sponsor',annual_net=19800)
    test('reuse',cost_reduction=90000)
    assert results['baseline']['market_proxy']['by_seven']==0
    assert results['sponsor']['market_proxy']['by_seven']>=270
    (w.OUT/'seven.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':
    run()
