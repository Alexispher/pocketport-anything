import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from pocketport.port_workflow import investigate, record_attempt, project_status, proof_gate
from pocketport.field_lab import CORE_SCENARIOS
from pocketport.mcp import handle

def save(p,obj):
    p.write_text(json.dumps(obj),encoding="utf-8")

class WorkflowTests(unittest.TestCase):
    def test_investigate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"owned.3dsx"
            p.write_bytes(struct.pack("<4sHH6I",b"3DSX",32,8,0,0,4,0,0,0)+bytes(24)+b"CODE")
            x=investigate(p,"pc","new3ds")
            self.assertEqual(x["image_map"]["format"],"3DSX")
            self.assertEqual(x["route_research"]["target"],"pc")
            self.assertEqual(x["input_sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(x["status"],"investigation-only")
            self.assertEqual(investigate(root,"new3ds")["directory_summary"]["file_categories"]["executable"],1)
    def test_journal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); journal=root/"notes"; ev=root/"log.txt"; ev.write_text("example")
            record_attempt(journal,"a1","build","fail","compiler rejected source",ev)
            record_attempt(journal,"a2","build","partial","fixed one dependency")
            with self.assertRaises(FileExistsError): record_attempt(journal,"a1","build","pass","overwrite")
            self.assertEqual([x["reported_outcome"] for x in project_status(journal)["attempts"]],["fail","partial"])
            with self.assertRaises(ValueError): record_attempt(journal,"../escape","build","pass","bad")
    def test_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            artifact=root/"owned.3dsx"
            artifact.write_bytes(struct.pack("<4sHH6I",b"3DSX",32,8,0,0,4,0,0,0)+bytes(24)+b"CODE")
            sha=hashlib.sha256(artifact.read_bytes()).hexdigest()
            for name,content in (("ref.txt",b"synthetic comparison"),("crash.txt",b"synthetic log"),("screen.png",b"\x89PNG\r\n\x1a\nsynthetic")):
                (root/name).write_bytes(content)
            (root/"frames.csv").write_text("frame_ms,heap_free_kb,linear_free_kb,vram_free_kb\n"+"32,100,50,20\n"*30)
            runs=[]
            for env in ("emulator","hardware"):
                field=env+".json"
                save(root/field,{"schema_version":1,"target":"new3ds","artifact":{"path":artifact.name,"sha256":sha},
                   "scenarios":[{"id":s,"environment":env,"result":"pass","evidence":"ref.txt","artifact_sha256":sha} for s in CORE_SCENARIOS]})
                runs.append({"environment":env,"field_manifest":field,"telemetry":"frames.csv","screenshot":"screen.png","reference_comparison":"ref.txt","crash_log":"crash.txt"})
            gate=root/"gate.json"
            save(gate,{"schema_version":1,"runs":runs[:1]})
            self.assertEqual(proof_gate(gate)["status"],"blocked")
            self.assertEqual(proof_gate(gate)["returncode"],1)
            save(gate,{"schema_version":1,"runs":runs})
            x=proof_gate(gate)
            self.assertEqual(x["status"],"ready-for-independent-review")
            self.assertEqual(x["returncode"],0)
            self.assertFalse(x["playable_verified"])
            (root/"screen.png").write_bytes(b"not png")
            self.assertEqual(proof_gate(gate)["status"],"blocked")
            artifact.write_bytes(b"3DSX")
            self.assertEqual(proof_gate(gate)["status"],"blocked")
    def test_mcp_investigation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"a.bin").write_bytes(b"unknown")
            ans=handle({"id":1,"method":"tools/call","params":{"name":"investigate","arguments":{"path":"a.bin","source":"auto","target":"pc"}}},root)
            self.assertFalse(ans["result"]["isError"])
            blocked=handle({"id":2,"method":"tools/call","params":{"name":"investigate","arguments":{"path":"../a.bin","source":"auto","target":"pc"}}},root)
            self.assertTrue(blocked["result"]["isError"])
