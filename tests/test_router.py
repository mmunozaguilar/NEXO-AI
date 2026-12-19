import hashlib,json,os,subprocess,sys,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
from router import route,Memory
from economics import compare_metered

class Router(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.file=self.root/"a.json";self.file.write_text('{"x":4}')
        self.lookup={"type":"json_lookup","file":"a.json","path":["x"]}
    def cache(self):
        m=Memory(self.root/"cache.sqlite");self.addCleanup(m.close);return m
    def test_source_change(self):
        m=self.cache()
        a=route(self.lookup,self.root,["a.json"],m)
        self.assertEqual(a["result"],4)
        self.assertTrue(route(self.lookup,self.root,["a.json"],m)["cache_hit"])
        self.file.write_text('{"x":7}')
        b=route(self.lookup,self.root,["a.json"],m)
        self.assertEqual(b["result"],7);self.assertFalse(b["cache_hit"])
    def test_no_unapproved_source(self):
        self.assertEqual(route(self.lookup,self.root,[])["route"],"review")
        self.file.write_text('{"x":1,"x":2}')
        self.assertEqual(route(self.lookup,self.root,["a.json"])["route"],"review")
    def test_expiry_and_corruption(self):
        m=self.cache()
        route(self.lookup,self.root,["a.json"],m)
        m.db.execute("UPDATE memory SET created=0");m.db.commit()
        self.assertFalse(route(self.lookup,self.root,["a.json"],m)["cache_hit"])
        m.db.execute("UPDATE memory SET result='999'");m.db.commit()
        b=route(self.lookup,self.root,["a.json"],m)
        self.assertEqual(b["result"],4);self.assertFalse(b["cache_hit"])
    def test_only_final_cached(self):
        m=self.cache()
        for task in ({"type":"draft","op":"rewrite","text":"test"},{"type":"request","text":"unknown"}):
            r=route(task,memory=m);self.assertFalse(r["final"])
        self.assertEqual(m.db.execute("SELECT COUNT(*) FROM memory").fetchone()[0],0)
    def test_metered_reconciliation(self):
        row={"task_sha256":"a"*64,"billing":"metered_api","source":"actual_usage_export","accepted":True,
             "config":"same-model-and-task","billed_usd":"0.10"}
        r=compare_metered([row],[{**row,"billed_usd":"0.00"}])
        self.assertEqual(r["reported_gross_difference_usd"],"0.10")
        self.assertIsNone(r["net_difference_usd"])
        with self.assertRaises(ValueError):compare_metered([row],[{**row,"accepted":False}])
        with self.assertRaises(ValueError):compare_metered([row],[{**row,"billing":"fixed_subscription"}])
        with self.assertRaises(ValueError):compare_metered([row],[{**row,"config":"different"}])
    def test_router_mcp(self):
        (self.root/"manual.md").write_text("# Test\n")
        req={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"nexo_route","arguments":{"task":self.lookup}}}
        p=subprocess.run([sys.executable,str(ROOT/"nexo_mcp.py"),"--root",str(self.root),"--route-json","a.json","manual.md"],
                         input=json.dumps(req)+"\n",capture_output=True,text=True,check=True)
        r=json.loads(json.loads(p.stdout)["result"]["content"][0]["text"])
        self.assertEqual(r["result"],4)
    def test_frozen_bank(self):
        subprocess.run([sys.executable,str(ROOT/"benchmarks/router/evaluate.py"),"--check"],check=True)
