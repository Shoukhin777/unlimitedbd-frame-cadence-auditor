import copy,json,subprocess,sys,tempfile,unittest,shutil,os
from pathlib import Path
from core import audit
ROOT=Path(__file__).resolve().parent
EX=json.loads((ROOT/"example.json").read_text())
class AuditTests(unittest.TestCase):
    def test_deterministic_no_mutation(self):
        obj=copy.deepcopy(EX); result=audit(obj)
        self.assertEqual(obj,EX);self.assertEqual(result,audit(obj))
    def test_cli_json(self):
        p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(ROOT/"example.json")],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),audit(EX))
    def test_cli_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"invalid.json";path.write_text("[]")
            p=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(path)],capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
    def test_gap(self):
        self.assertEqual(audit(EX)["candidate_frames"],[4])
    def test_regular(self):
        self.assertFalse(audit(dict(EX,timestamps_us=EX["timestamps_us"][:4]))["needs_review"])
    def test_repeat(self):
        self.assertEqual(audit(dict(EX,timestamps_us=[0,33333,33333]))["nonpositive_intervals"],1)
    def test_tolerance(self):
        self.assertFalse(audit(dict(EX,timestamps_us=[0,33000,67000]))["needs_review"])
    def test_invalid(self):
        with self.assertRaises(ValueError): audit(dict(EX,target_fps=0))

    def test_synthetic_media(self):
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            if os.environ.get("UBD_REQUIRE_FFMPEG")=="1": self.fail("FFmpeg and FFprobe required")
            self.skipTest("external FFmpeg and FFprobe not installed")
        from fixtures import make_fixture
        with tempfile.TemporaryDirectory() as tmp:
            path=make_fixture(tmp,'motion')
            args=[sys.executable,str(ROOT/"tool.py"),"--media",str(path)]
            pass
            p=subprocess.run(args,capture_output=True,text=True,timeout=90)
            self.assertEqual(p.returncode,0,p.stderr)
            result=json.loads(p.stdout)
            self.assertFalse(result["needs_review"])
