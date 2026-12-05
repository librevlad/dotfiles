import importlib.util
from pathlib import Path
import tempfile
import unittest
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
            (home/".config").symlink_to(outside, target_is_directory=True)
            module.install(home, True)
            self.assertEqual(list(Path(outside).iterdir()), [])
if __name__ == "__main__":
    unittest.main()
