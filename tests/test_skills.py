import importlib.util
from pathlib import Path
import tempfile, unittest, zipfile
spec=importlib.util.spec_from_file_location("skills",Path(__file__).parents[1]/"skills.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class SkillsTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/"src";dst=root/"dst";dst.mkdir()
            skill=src/".claude/skills/example";skill.mkdir(parents=True)
            (skill/"SKILL.md").write_text("example")
            (skill/"helper.py").write_text("print(1)")
            (src/".claude/settings.json").write_text("{}")
            z=root/"skills.zip";m.export(src,z)
            with zipfile.ZipFile(z) as f:self.assertEqual(set(f.namelist()),{"manifest.json",".claude/skills/example/SKILL.md"})
            m.restore(dst,z,False);self.assertFalse((dst/".claude").exists())
            m.restore(dst,z,True)
            target=dst/".claude/skills/example/SKILL.md";self.assertEqual(target.read_text(),"example")
            target.write_text("custom");m.restore(dst,z,True);self.assertEqual(target.read_text(),"custom")
    def test_paths(self):
        self.assertFalse(m.valid(".codex/skills/.system/test/SKILL.md"))
        self.assertFalse(m.valid(".claude/skills/example/../../settings.json"))
