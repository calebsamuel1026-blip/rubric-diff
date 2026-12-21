import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from rubric_diff import compare, main

HERE = Path(__file__).parent
sample = {"id":"case", "reference":6, "before":7, "after":6}


class Checks(unittest.TestCase):
    def test_threshold(self):
        metrics = compare([sample])["all"]["metrics"]
        self.assertEqual(metrics["false_pass"]["improved"], 1)
        self.assertEqual(metrics["strict_miss"]["improved"], 1)

    def test_lower_boundary(self):
        row = dict(sample, reference=4, before=3, after=5)
        self.assertEqual(compare([row])["all"]["metrics"]["strict_miss"]["improved"], 1)

    def test_false_fail(self):
        row = dict(sample, reference=7, before=7, after=6)
        self.assertEqual(compare([row])["all"]["metrics"]["false_fail"]["worsened"], 1)

    def test_errors(self):
        for rows in [[], [sample, sample], [dict(sample, id="")], [dict(sample, text="private")],
                     [dict(sample, reference=True)], [dict(sample, after=None)],
                     [dict(sample, group="all")], [dict(sample, before=11)]]:
            with self.assertRaises(ValueError):
                compare(rows)

    def test_config(self):
        for kwargs in [dict(threshold=4),dict(cuts=(3,2)),dict(tolerance=-1)]:
            with self.assertRaises(ValueError):
                compare([sample], **kwargs)

    def test_subgroup_regression(self):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main([str(HERE/"example.jsonl")]),1)
        summary = json.loads(out.getvalue())
        self.assertEqual(summary["all"]["metrics"]["false_pass"]["after"],1)
        self.assertEqual(summary["spoken"]["metrics"]["false_pass"]["worsened"],1)

    def test_cancelled_regression(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"scores.jsonl"
            rows = [sample, dict(sample,id="other",before=6,after=7)]
            p.write_text("\n".join(map(json.dumps,rows)),encoding="utf-8")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(p)]),0)
                self.assertEqual(main([str(p),"--gate","each"]),1)
                self.assertEqual(main([str(p),"--gate","off"]),0)
            self.assertNotIn('"other"',out.getvalue())

    def test_invalid_cli(self):
        result = subprocess.run([sys.executable, "-I", str(HERE/"rubric_diff.py"), str(HERE/"LICENSE")],
                                capture_output=True)
        self.assertEqual(result.returncode,2)
        self.assertEqual(result.stdout,b"")
