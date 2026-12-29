"""Offline checks. No credentials or outbound connections required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

import run
from extractors.utils import save_dataset


class ExtractorTests(unittest.TestCase):
    def test_entrypoints(self):
        for step in run.PLAN["steps"]:
            path = run.ROOT / "extractors" / (step["name"] + ".py")
            compile(path.read_bytes(), str(path), "exec")
            self.assertTrue(any(step["outputs"].values()))

    def test_write_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ", {"DATASETS_DIR": tmp}):
            path = save_dataset(pd.DataFrame({"value": [3.5]}), "test.csv")
            self.assertTrue(run.has_data(path))
            self.assertEqual(pd.read_csv(path).value.tolist(), [3.5])
            path.write_text("value\n")
            self.assertFalse(run.has_data(path))
            with self.assertRaises(ValueError):
                save_dataset(pd.DataFrame(), "../escape.csv")

    def test_redaction(self):
        self.assertEqual(run.redact("secret=x+y url?key=example", ["x y"]),
                         "secret=[redacted] url?key=[redacted]")


if __name__ == "__main__":
    unittest.main()
