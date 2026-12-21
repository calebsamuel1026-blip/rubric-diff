import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from rubric_diff import main, read_rows


class JsonLines(unittest.TestCase):
    def test_duplicates_cannot_mask_regression(self):
        for key in ["id", "group", "reference", "before", "after"]:
            with self.subTest(key=key):
                line = '{"' + key + '":1,"' + key + '":7}'
                with self.assertRaisesRegex(ValueError, "duplicate field at row 2"):
                    list(read_rows(["{}", line]))

    def test_escaped_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate field"):
            list(read_rows([r'{"after":0,"\u0061fter":7}']))

    def test_cli_no_partial_report_or_field_leak(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "scores.jsonl"
            p.write_text('{"id":"ok","reference":7,"before":7,"after":7}\n'
                         '{"sensitive":1,"sensitive":2}\n', encoding="utf-8-sig")
            err, out = io.StringIO(), io.StringIO()
            with redirect_stderr(err), redirect_stdout(out):
                self.assertEqual(main([str(p), "--gate", "off"]), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(err.getvalue().strip(), "Invalid input: duplicate field at row 2")

    def test_invalid_line_has_location(self):
        with self.assertRaisesRegex(ValueError, "invalid JSON at row 2"):
            list(read_rows(["{}", "{"]))
