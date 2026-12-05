import importlib.util
from pathlib import Path
import tempfile
import unittest
import os
import subprocess
spec = importlib.util.spec_from_file_location("dotfiles", Path(__file__).parents[1] / "install.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class InstallTest(unittest.TestCase):
    def test_plan_apply_preserve_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            home=Path(d)
            (home/".vimrc").write_text("custom")
            module.install(home, False)
            self.assertFalse((home/".config").exists())
            module.install(home, True)
            self.assertEqual((home/".vimrc").read_text(),"custom")
            self.assertTrue((home/".config/fish/conf.d/provision.fish").is_file())
            self.assertFalse((home/".config/i3/config").exists())
            module.install(home, True, True)
            self.assertTrue((home/".config/i3/config").is_file())
            self.assertEqual((home/".vimrc").read_text(),"custom")
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
            home=Path(d)
            try:
                (home/".config").symlink_to(outside, target_is_directory=True)
            except OSError as exc:
                if os.name=="nt" and getattr(exc,"winerror",None)==1314:
                    self.skipTest("Windows symlink privilege unavailable")
                raise
            module.install(home, True)
            self.assertEqual(list(Path(outside).iterdir()), [])
    @unittest.skipUnless(os.name=="nt","Windows junction test")
    def test_junction(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
            home=Path(d)
            link=home/".config"
            result=subprocess.run(["cmd.exe","/d","/c","mklink","/J",str(link),outside],capture_output=True)
            if result.returncode:
                self.skipTest("Junction creation unavailable")
            try:
                module.install(home,True)
                self.assertEqual(list(Path(outside).iterdir()),[])
            finally:
                link.rmdir()
if __name__ == "__main__":
    unittest.main()
