import io
import json
import os
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from evalkit.cli import main


class _Echo(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0) or 0))
        try:
            messages = json.loads(body).get("messages") or []
            prompt = messages[-1]["content"] if messages else ""
        except (ValueError, KeyError, IndexError):
            prompt = ""
        payload = json.dumps({"choices": [{"message": {"role": "assistant", "content": f"echo: {prompt}"}}]}).encode("utf-8")
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Echo)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/v1/chat/completions"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def _suite(self, cases):
        path = os.path.join(self.dir.name, "suite.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"cases": cases}, f)
        return path

    def test_all_pass_exit_0(self):
        # the echo server replies "echo: <prompt>", so a contains check on the prompt passes
        suite = self._suite([{"name": "echoed", "prompt": "hello", "checks": [{"type": "contains", "value": "hello"}]}])
        code, out, _ = run([suite, "--url", self.url])
        self.assertEqual(code, 0)
        self.assertIn("1/1 runs passed", out)

    def test_failure_exit_1(self):
        suite = self._suite([{"name": "nope", "prompt": "hello", "checks": [{"type": "contains", "value": "goodbye"}]}])
        code, out, _ = run([suite, "--url", self.url])
        self.assertEqual(code, 1)
        self.assertIn("fail", out)

    def test_min_pass_rate(self):
        cases = [
            {"name": "a", "prompt": "hello", "checks": [{"type": "contains", "value": "hello"}]},
            {"name": "b", "prompt": "hello", "checks": [{"type": "contains", "value": "goodbye"}]},
        ]
        suite = self._suite(cases)  # 1 of 2 pass -> 0.5
        self.assertEqual(run([suite, "--url", self.url])[0], 1)  # default min 1.0
        self.assertEqual(run([suite, "--url", self.url, "--min-pass-rate", "0.5"])[0], 0)

    def test_json_output(self):
        suite = self._suite([{"name": "a", "prompt": "hi", "checks": [{"type": "contains", "value": "hi"}]}])
        _, out, _ = run([suite, "--url", self.url, "--json"])
        self.assertEqual(json.loads(out)["pass_rate"], 1.0)

    def test_bad_suite_exit_2(self):
        bad = os.path.join(self.dir.name, "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(run([bad, "--url", self.url])[0], 2)

    def test_invalid_min_pass_rate_exit_2(self):
        suite = self._suite([{"name": "a", "prompt": "hi", "checks": [{"type": "contains", "value": "hi"}]}])
        for bad_rate in ["-0.1", "1.1", "nan", "inf", "-inf"]:
            code, _, err = run([suite, "--url", self.url, f"--min-pass-rate={bad_rate}"])
            self.assertEqual(code, 2, msg=f"expected exit 2 for --min-pass-rate={bad_rate}")
            self.assertIn("min-pass-rate", err)

    def test_api_key_env_missing_or_empty_exits_2(self):
        suite = self._suite([{"name": "a", "prompt": "hi", "checks": [{"type": "contains", "value": "hi"}]}])
        env_var = "EVALKIT_TEST_MISSING_KEY"
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(env_var, None)
            code, _, err = run([suite, "--url", self.url, "--api-key-env", env_var])
            self.assertEqual(code, 2)
            self.assertIn(env_var, err)

        with mock.patch.dict(os.environ, {env_var: ""}, clear=False):
            code, _, err = run([suite, "--url", self.url, "--api-key-env", env_var])
            self.assertEqual(code, 2)
            self.assertIn(env_var, err)


if __name__ == "__main__":
    unittest.main()
