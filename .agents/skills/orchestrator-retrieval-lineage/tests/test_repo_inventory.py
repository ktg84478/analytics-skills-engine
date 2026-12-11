"""Run with python -m unittest discover -s <skill>/tests."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

script = Path(__file__).resolve().parents[1] / "scripts" / "repo_inventory.py"
spec = importlib.util.spec_from_file_location("repo_inventory", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Fixture")
        (self.root / "README.md").write_text("Repository fixture")
        self.git("add", "README.md")
        self.git("commit", "-qm", "fixture")

    def git(self, *args):
        subprocess.check_call(["git", "-C", str(self.root), *args])

    def test_branch_and_candidate_markers(self):
        (self.root / "retrieval.py").write_text("def retrieve():\n    return 'gs://sample/data/'\n")
        (self.root / "pipeline.sql").write_text("CREATE TABLE target AS SELECT * FROM source;\n")
        result = module.inventory(self.root)
        self.assertTrue(result["dirty"])
        self.assertEqual(len(result["head"]), 40)
        by = {x["path"]: x for x in result["files"]}
        self.assertEqual(by["retrieval.py"]["python_symbols"][0]["name"], "retrieve")
        self.assertIn("data_sink", by["pipeline.sql"]["candidate_markers"])
        self.assertNotIn("gs://sample/data/", str(result))

    def test_secret_size_and_limits(self):
        (self.root / ".env").write_text("PASSWORD=sentinel")
        (self.root / "large.sql").write_text("X" * 500)
        (self.root / "small.sql").write_text("SELECT 1")
        result = module.inventory(self.root, max_files=10, max_bytes=100)
        self.assertEqual(result["skipped_counts"]["sensitive_name"], 1)
        self.assertEqual(result["skipped_counts"]["size_limit"], 1)
        self.assertNotIn("sentinel", str(result))
        capped = module.inventory(self.root, max_files=1)
        self.assertEqual(capped["scanned_files"], 1)
        self.assertGreater(capped["skipped_counts"]["file_limit"], 0)

    def test_symlink_not_read(self):
        outside = self.root.parent / "outside-fixture.sql"
        try:
            (self.root / "link.sql").symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")
        result = module.inventory(self.root)
        self.assertEqual(result["skipped_counts"]["symlink"], 1)

if __name__ == "__main__":
    unittest.main()
