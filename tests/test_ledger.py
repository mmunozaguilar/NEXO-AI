import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nexo_ledger import connect,start,finish,report

class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=connect(Path(self.tmp.name)/"private.db")
    def tearDown(self):
        self.db.close();self.tmp.cleanup()
    def test_cost_includes_failure(self):
        for accepted,cost in ((True,"0.12"),(False,"0.08")):
            finish(self.db,start(self.db,"baseline"),"cloud",accepted,2,1,"metered",cost,"0.01")
        r=report(self.db)["arms"]["baseline"]
        self.assertEqual(r["accepted"],1)
        self.assertEqual(r["reported_billed_per_accepted"],"0.20")
        self.assertEqual(r["reported_total_per_accepted"],"0.22")
    def test_unknown_not_zero(self):
        finish(self.db,start(self.db,"routed"),"cloud",True,1,0,"subscription")
        self.assertIsNone(report(self.db)["arms"]["routed"]["reported_billed_per_accepted"])
    def test_pending_and_duplicate(self):
        k=start(self.db,"routed")
        self.assertEqual(report(self.db)["arms"]["routed"]["pending"],1)
        finish(self.db,k,"cpu",True,0,0,"offline",energy="0.01")
        with self.assertRaises(ValueError):finish(self.db,k,"cpu",True,0,0,"offline")
        self.assertEqual(report(self.db)["arms"]["routed"]["reported_total_per_accepted"],"0.01")
    def test_bad_metadata(self):
        k=start(self.db,"routed")
        with self.assertRaises(ValueError):finish(self.db,k,"cpu",True,1,0,"offline")
        with self.assertRaises(ValueError):finish(self.db,k,"cloud",True,1,0,"subscription","0.01")
    def test_shared_agents_unknown(self):
        finish(self.db,start(self.db,"baseline","astra"),"cloud",True,None,None,"subscription")
        finish(self.db,start(self.db,"routed","claude"),"cpu",True,0,0,"offline")
        a=report(self.db,"astra")["arms"]["baseline"]
        self.assertIsNone(a["cloud_calls"])
        self.assertIsNone(a["corrections"])
        self.assertEqual(report(self.db,"claude")["arms"]["routed"]["accepted"],1)
        self.assertEqual(report(self.db)["arms"]["routed"]["accepted"],1)
    def test_coverage_and_quality(self):
        finish(self.db,start(self.db,"routed"),"cpu",True,0,0,"offline")
        finish(self.db,start(self.db,"routed"),"cloud",False,None,2,"subscription")
        start(self.db,"routed")
        r=report(self.db)["arms"]["routed"]
        self.assertEqual(r["offline_accepted"],1)
        self.assertEqual(r["offline_accepted_pct_closed"],50)
        self.assertEqual(r["accepted_pct_closed"],50)
        self.assertEqual(r["pending"],1)
        self.assertEqual(r["telemetry_coverage"],{"cloud_calls":1,"corrections":2,"billed_usd":1,"energy_usd":0})
        self.assertIsNone(r["reported_billed_per_accepted"])
        self.assertGreaterEqual(r["elapsed_to_closure_seconds"],0)
