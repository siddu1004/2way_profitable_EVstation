import json, unittest
from unittest.mock import patch, MagicMock
from outlook import CASES, chat, simulate, validate

class OutlookTests(unittest.TestCase):
    def test_bounds(self):
        for bad in [[.9,1,.08], [0,-1,.1], [.1,1,float('nan')]]:
            with self.assertRaises(ValueError):
                validate(dict(CASES,slow=bad))

    @patch.dict('os.environ',{'FORECAST_URL':'http://localhost:8080/chat',
                              'FORECAST_MODEL':'one','ADVISOR_MODEL':'two',
                              'ADVISOR_URL':'http://localhost:9000/chat'})
    @patch('urllib.request.urlopen')
    def test_roles(self,request):
        for role,answer in [('FORECAST',CASES),('ADVISOR',{'risk':'weak demand'})]:
            res=MagicMock()
            res.read.return_value=json.dumps({'choices':[{'message':{'content':json.dumps(answer)}}]})
            request.return_value.__enter__.return_value=res
            self.assertEqual(chat(role,'task',{}),answer)

    def test_paths(self):
        r=simulate(CASES,paths=10)['results']
        self.assertLess(r['quiet_weekends']['median_NPV_INR'],r['market_proxy']['median_NPV_INR'])
        self.assertGreater(r['rapid']['median_NPV_INR'],r['slow']['median_NPV_INR'])
        self.assertEqual(r['slow']['median_discounted_recovery_year'],'>15')
