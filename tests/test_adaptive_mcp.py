import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
import adaptive

class AdaptiveMCP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/"Alpha-spec.md").write_text("# Alpha\nSafe threshold is 41.\n")
        (self.root/"Beta-notes.md").write_text("# Beta\nOther threshold is 91.\n")
        self.paths=["Alpha-spec.md","Beta-notes.md"]
    def test_named(self):
        r=adaptive.select("What is the Alpha threshold?",self.root,self.paths)
        self.assertEqual(r.route,"explicit_source")
        self.assertIn("41",r.text)
        self.assertNotIn("91",r.text)
    def test_ambiguous(self):
        r=adaptive.select("Which threshold?",self.root,self.paths)
        self.assertEqual(r.route,"full_uncertain_scope")
        self.assertIn("41",r.text);self.assertIn("91",r.text)
    def test_comparison(self):
        r=adaptive.select("Compare Alpha with another threshold",self.root,self.paths)
        self.assertEqual(r.route,"full_ambiguous_comparison")
        r=adaptive.select("Compare Alpha and Beta",self.root,self.paths)
        self.assertEqual(len(r.sources),2)
    def test_block_paths(self):
        (self.root/".secret.txt").write_text("private")
        for path in ("../private.md",".secret.txt"):
            with self.assertRaises(ValueError):adaptive.select("test",self.root,[path])
    def run_mcp(self,requests,cap=96000):
        data="".join(json.dumps(x)+"\n" for x in requests)
        p=subprocess.run([sys.executable,str(ROOT/"nexo_mcp.py"),"--root",str(self.root),"--max-bytes",str(cap),*self.paths],
                         input=data,capture_output=True,text=True,check=True)
        return [json.loads(x) for x in p.stdout.splitlines()]
    def req(self,id,method,params=None):
        return dict(jsonrpc="2.0",id=id,method=method,params=params or {})
    def test_protocol(self):
        rr=self.run_mcp([self.req(1,"initialize",{"protocolVersion":"2025-06-18"}),
             {"jsonrpc":"2.0","method":"notifications/initialized"},
             self.req(2,"tools/list"),self.req(3,"tools/call",{"name":"nexo_context","arguments":{"question":"Alpha threshold"}})])
        self.assertEqual(len(rr),3)
        self.assertEqual(rr[0]["result"]["protocolVersion"],"2025-06-18")
        self.assertEqual(rr[1]["result"]["tools"][0]["name"],"nexo_context")
        self.assertIn("41",rr[2]["result"]["content"][0]["text"])
    def test_mcp_reject_paths_and_cap(self):
        r=self.run_mcp([self.req(1,"tools/call",{"name":"nexo_context","arguments":{"question":"Alpha","files":["../a"]}})])
        self.assertEqual(r[0]["error"]["code"],-32602)
        (self.root/"Alpha-spec.md").write_text("x"*4096)
        r=self.run_mcp([self.req(2,"tools/call",{"name":"nexo_context","arguments":{"question":"Alpha"}})],cap=1024)
        self.assertTrue(r[0]["result"]["isError"])
