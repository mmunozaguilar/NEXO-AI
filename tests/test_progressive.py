import json,sys,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
from progressive import cascade,Budget,skip_models
from incremental import packet,apply_packet,acknowledgment
TASK={"type":"draft","op":"rewrite","text":"example"}
def valid(*args):return {"text":"draft","completion_tokens":4,"prompt_tokens":10}

class Progressive(unittest.TestCase):
    def test_unverified_never_final(self):
        r=cascade(TASK,backends={"swift":valid,"original":valid})
        self.assertFalse(r["final"]);self.assertEqual(r["model_calls"],1)
        self.assertEqual(r["attempts"][0]["status"],"unverified_candidate")
    def test_budget(self):
        r=cascade(TASK,backends={"swift":valid,"original":valid},verify=lambda *_:False,
                  budget=Budget(output_tokens=5,per_attempt_tokens=5))
        self.assertEqual(r["model_calls"],1);self.assertEqual(r["reserved_output_tokens"],5)
        self.assertFalse(r["final"])
        r=cascade(TASK,backends={"swift":valid},budget=Budget(input_bytes=1))
        self.assertEqual(r["model_calls"],0)
    def test_over_budget_and_incomplete(self):
        for reply in ({"text":"draft","completion_tokens":999,"incomplete":False},{"text":"draft","incomplete":True}):
            r=cascade(TASK,backends={"swift":lambda *_:reply},verify=lambda *_:True,budget=Budget(output_tokens=10))
            self.assertFalse(r["final"])
    def test_feedback(self):
        rows=[dict(stage="swift",kind="rewrite",case_id=str(i),verified=True,passed=i>=6) for i in range(20)]
        self.assertEqual(skip_models(rows,"rewrite"),{"swift"})
        self.assertEqual(skip_models(rows[:1]*30,"rewrite"),set())
        self.assertEqual(skip_models([{**r,"verified":False} for r in rows],"rewrite"),set())
        r=cascade(TASK,backends={"swift":valid,"original":valid},verify=lambda *_:True,feedback=rows)
        self.assertEqual(r["route"],"original");self.assertEqual(r["model_calls"],1)
    def test_delta(self):
        original={"a":"old","b":"removed"}
        current={"a":"new","c":"added"}
        recovered,ack=apply_packet(None,packet(original))
        p=packet(current,ack)
        self.assertEqual(p["deleted"],["b"])
        self.assertEqual(apply_packet(recovered,p)[0],current)
        with self.assertRaises(ValueError):apply_packet({"a":"wrong"},p)
        p["changed"]["a"]="corrupt"
        with self.assertRaises(ValueError):apply_packet(recovered,p)
    def test_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"nexo_progressive.py")],input='{"type":"request","text":"suma 4 y 9"}',text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(r.stdout)["result"],"13")
        r=subprocess.run([sys.executable,str(ROOT/"nexo_progressive.py"),"--backend","swift=8090:x"],input="{}",text=True,capture_output=True)
        self.assertNotEqual(r.returncode,0)
    def test_frozen_bank(self):
        subprocess.run([sys.executable,str(ROOT/"benchmarks/progressive/evaluate.py"),"--check"],check=True)
