import json
import os
import tempfile
import unittest

from evalkit import SuiteError, load_suite, run_suite


class TestRunSuite(unittest.TestCase):
    def test_pass_and_fail(self):
        cases = [
            {"name": "ok", "prompt": "p", "checks": [{"type": "contains", "value": "yes"}]},
            {"name": "bad", "prompt": "p", "checks": [{"type": "contains", "value": "no"}]},
        ]
        report = run_suite(cases, generate=lambda p: "yes indeed")
        self.assertEqual(report.cases[0].status, "pass")
        self.assertEqual(report.cases[1].status, "fail")
        self.assertEqual(report.pass_rate, 0.5)

    def test_repeats_detect_flakiness(self):
        state = {"i": 0}

        def gen(prompt):
            state["i"] += 1
            return "yes" if state["i"] % 2 == 1 else "no"  # alternates

        cases = [{"name": "c", "prompt": "p", "checks": [{"type": "contains", "value": "yes"}]}]
        report = run_suite(cases, gen, repeats=4)
        self.assertEqual(report.cases[0].passes, 2)
        self.assertEqual(report.cases[0].repeats, 4)
        self.assertEqual(report.cases[0].status, "flaky")
        self.assertEqual(report.pass_rate, 0.5)

    def test_generate_error_is_a_failure(self):
        def boom(prompt):
            raise RuntimeError("endpoint down")

        cases = [{"name": "c", "prompt": "p", "checks": [{"type": "contains", "value": "x"}]}]
        report = run_suite(cases, boom)
        self.assertEqual(report.cases[0].status, "fail")
        self.assertIn("endpoint down", report.cases[0].sample_failures[0])

    def test_to_dict(self):
        cases = [{"name": "c", "prompt": "p", "checks": [{"type": "contains", "value": "yes"}]}]
        d = run_suite(cases, lambda p: "yes", repeats=2).to_dict()
        self.assertEqual(d["runs"], 2)
        self.assertEqual(d["pass_rate"], 1.0)
        self.assertEqual(d["cases"][0]["status"], "pass")


class TestLoadSuite(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def _write(self, text):
        path = os.path.join(self.dir.name, "s.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_list_and_dict_forms(self):
        case = {"name": "c", "prompt": "p", "checks": []}
        self.assertEqual(load_suite(self._write(json.dumps([case]))), [case])
        self.assertEqual(load_suite(self._write(json.dumps({"cases": [case]}))), [case])

    def test_bad_json(self):
        with self.assertRaises(SuiteError):
            load_suite(self._write("{not json"))

    def test_wrong_shape(self):
        with self.assertRaises(SuiteError):
            load_suite(self._write(json.dumps({"nope": 1})))

    def test_missing_file(self):
        with self.assertRaises(SuiteError):
            load_suite(os.path.join(self.dir.name, "nope.json"))

    def test_invalid_utf8_raises_suite_error(self):
        path = os.path.join(self.dir.name, "bad_utf8.json")
        with open(path, "wb") as f:
            f.write(b"\xff\xfe\x00\x01")
        with self.assertRaises(SuiteError):
            load_suite(path)


if __name__ == "__main__":
    unittest.main()
