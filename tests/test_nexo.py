import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"NEXO"))
import auxiliar as aux
import compartido as core
import nexo
import citron

class Selection(unittest.TestCase):
    e="Búsqueda literal · evidencia parcial\n"+"".join(
        f"=== f:{i+1} ===\n"+str(i)*900+"\n" for i in range(3))
    @patch.object(aux,"disponibilidad",return_value="")
    def test_valid(self,_):
        self.assertIn("Selección parcial",aux.elegir("datos",self.e,lambda _: "[0]"))
    @patch.object(aux,"disponibilidad",return_value="")
    def test_fallback(self,_):
        for answer in ("[]","[true]","[-1]","[9]","not json","[0,1,2]"):
            self.assertEqual(aux.elegir("datos",self.e,lambda _:answer),self.e)
        self.assertEqual(aux.elegir("datos",self.e,Mock(side_effect=TimeoutError)),self.e)
    def test_comparison(self):
        ask=Mock()
        self.assertEqual(aux.elegir("comparar dos rutas",self.e,ask),self.e)
        ask.assert_not_called()
    @patch.object(aux,"disponibilidad",return_value="GPU reserved")
    def test_busy(self,_):
        ask=Mock()
        self.assertEqual(aux.elegir("datos",self.e,ask),self.e)
        ask.assert_not_called()
    def test_paths(self):
        with tempfile.TemporaryDirectory() as d, patch.object(core,"ROOT",Path(d)):
            p=Path(d)/"file.md"
            p.write_text("dato_id: 42\n")
            self.assertIn("42",core.docs("dato_id",["file.md"],literal=True))
            for path in ("../file.md",".env","missing.md"):
                with self.assertRaises(ValueError): core.docs("q",[path],literal=True)
    def test_codec(self):
        rows=[(1,"2026-12-19T01:02:03-06:00","test","a","line1\n§ line2",None),
              (2,"2026-12-19T01:03:03-06:00","test","b","/path/to/project/",'["x.md"]')]
        for dictionary in (False,True):
            self.assertEqual(nexo.unpack(nexo.pack(rows,dictionary)),rows)
    def test_no_network_by_default(self):
        p=subprocess.run([sys.executable,str(ROOT/"nexo_ai.py"),"--root",str(ROOT),"dato",
                          "Citron-300/attention-tile-auditoria.md"],capture_output=True,text=True,check=True)
        self.assertIn("Citron-300/attention-tile-auditoria.md",p.stdout)
    def test_model_response(self):
        response={"choices":[{"finish_reason":"stop","message":{"content":"[0]"}}]}
        with patch.object(citron,"request",side_effect=[{"data":[{"id":"Qwen"}]},response]):
            self.assertEqual(citron.ask("test"),"[0]")
    def test_frozen_replay(self):
        subprocess.run([sys.executable,str(ROOT/"NEXO/ineditas6/replay.py")],check=True)
