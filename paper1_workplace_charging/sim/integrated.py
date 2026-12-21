"""Matched comparisons against the employee-only case in the original draft."""
import json
from outlook import simulate, CASES, w

def run():
    scenarios=dict(CASES, weekdays=[.2181,0,.08])
    rows={}
    def add(label,n=22,case='market_proxy',**kwargs):
        r=simulate(scenarios,start=n,**kwargs)['results']
        rows[label]=r[case]
        return r

    add('employees_25',sockets=25,target=1,employee_only=True,discount=0)
    add('employees_15',target=1,employee_only=True,discount=0)
    add('employees_15_discount',target=1,employee_only=True)
    add('employees_15_partial',employee_only=True)
    add('students_10',10)
    add('fixed_13',fixed_student=13)
    add('negative_orders',policy='orders')
    add('bandit',policy='bandit')
    main=add('dynamic_22')
    for k in ('weekdays','quiet_weekends','price_sensitive'):
        rows[k]=main[k]
    full=add('full_22',target=1)
    for key in ('weekdays','quiet_weekends','price_sensitive'):
        rows['full_'+key]=full[key]
    add('full_fixed',target=1,fixed_student=13)
    add('full_orders',target=1,policy='orders')
    add('full_bandit',target=1,policy='bandit')
    add('full_25',25,target=1)
    assert rows['dynamic_22']['by_seven']==274
    assert rows['students_10']['median_NPV_INR']==68903
    assert rows['employees_15_partial']['annual_savings_per_employee']==rows['dynamic_22']['annual_savings_per_employee']
    for r in rows.values():
        assert (r['campus_floor']<r['employee_price'])==(r['median_NPV_INR']>0)
    (w.OUT/'integrated.json').write_text(json.dumps(rows,indent=2))
    for k,r in rows.items():
        print(k,*[r[a] for a in ('median_NPV_INR','median_discounted_recovery_year',
              'by_seven','campus_floor','employee_price','employee_solar_share','annual_savings_per_employee')])
if __name__=='__main__':
    run()
