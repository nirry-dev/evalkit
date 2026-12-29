import unittest

from evalkit import evaluate_check


def ok(output, check):
    return evaluate_check(output, check)[0]


class TestCheckers(unittest.TestCase):
    def test_contains(self):
        self.assertTrue(ok("hello world", {"type": "contains", "value": "world"}))
        self.assertFalse(ok("hello", {"type": "contains", "value": "world"}))
        self.assertTrue(ok("HELLO", {"type": "contains", "value": "hello", "ignore_case": True}))

    def test_not_contains(self):
        self.assertTrue(ok("fine", {"type": "not_contains", "value": "error"}))
        self.assertFalse(ok("an error", {"type": "not_contains", "value": "error"}))

    def test_equals(self):
        self.assertTrue(ok("  yes \n", {"type": "equals", "value": "yes"}))
        self.assertFalse(ok("yes.", {"type": "equals", "value": "yes"}))

    def test_regex(self):
        self.assertTrue(ok("order #42", {"type": "regex", "pattern": r"#\d+"}))
        self.assertFalse(ok("no number", {"type": "regex", "pattern": r"#\d+"}))
        self.assertTrue(ok("MATCH", {"type": "not_regex", "pattern": r"\d"}))

    def test_json(self):
        self.assertTrue(ok('{"a":1}', {"type": "json_valid"}))
        self.assertFalse(ok("{nope", {"type": "json_valid"}))
        self.assertTrue(ok('{"a":1,"b":2}', {"type": "json_has_keys", "keys": ["a", "b"]}))
        self.assertFalse(ok('{"a":1}', {"type": "json_has_keys", "keys": ["a", "b"]}))
        self.assertFalse(ok("[1,2]", {"type": "json_has_keys", "keys": ["a"]}))

    def test_includes(self):
        self.assertTrue(ok("a b c", {"type": "includes_all", "values": ["a", "c"]}))
        self.assertFalse(ok("a b", {"type": "includes_all", "values": ["a", "z"]}))
        self.assertTrue(ok("a b", {"type": "includes_any", "values": ["z", "b"]}))

    def test_length(self):
        self.assertTrue(ok("abc", {"type": "max_length", "chars": 5}))
        self.assertFalse(ok("abcdef", {"type": "max_length", "chars": 5}))
        self.assertTrue(ok("abcdef", {"type": "min_length", "chars": 3}))

    def test_unknown_and_missing(self):
        self.assertFalse(ok("x", {"type": "nonsense"}))
        passed, reason = evaluate_check("x", {"type": "contains"})  # no "value"
        self.assertFalse(passed)
        self.assertIn("invalid check", reason)
        self.assertIn("missing field", reason)

    def test_invalid_check_values_return_failure(self):
        for check in [
            {"type": "regex", "pattern": "[unclosed"},
            {"type": "not_regex", "pattern": "("},
            {"type": "max_length"},
            {"type": "min_length", "chars": "five"},
            {"type": "contains", "value": 123},
            {"type": "includes_all", "values": None},
        ]:
            passed, reason = evaluate_check("abc", check)
            self.assertFalse(passed, msg=f"expected failure for {check}")
            self.assertIn("invalid check", reason)


if __name__ == "__main__":
    unittest.main()
