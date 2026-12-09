"""Tests for skills/endurance-coach/scripts/intervals_icu.py with a mocked HTTP transport."""
import base64
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
import urllib.parse
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "endurance-coach" / "scripts" / "intervals_icu.py"
spec = importlib.util.spec_from_file_location("intervals_icu", SCRIPT)
icu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(icu)

KEY = "s3cr3t-key-value"


class FakeTransport:
    """Records requests; answers from a list of (status, headers, body) or a callable."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append({"method": method, "url": url, "headers": headers,
                           "body": json.loads(body) if body else None})
        resp = self.responses.pop(0)
        if callable(resp):
            resp = resp(method, url)
        status, hdrs, payload = resp
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return status, hdrs, data


def parsed(call):
    u = urllib.parse.urlsplit(call["url"])
    return u.path, dict(urllib.parse.parse_qsl(u.query))


def run_cli(argv, transport, env=None):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = icu.main(argv, transport=transport, env=env if env is not None else {"INTERVALS_API_KEY": KEY})
    return code, out.getvalue(), err.getvalue()


class ReadTests(unittest.TestCase):
    def test_activities_uses_basic_auth_and_date_range(self):
        t = FakeTransport([(200, {}, [{"id": "i1", "type": "Run"}])])
        code, out, _ = run_cli(["activities", "--oldest", "2025-12-01", "--newest", "2026-01-01"], t)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), [{"id": "i1", "type": "Run"}])
        path, q = parsed(t.calls[0])
        self.assertEqual(path, "/api/v1/athlete/0/activities")
        self.assertEqual(q, {"oldest": "2025-12-01", "newest": "2026-01-01"})
        expected = "Basic " + base64.b64encode(f"API_KEY:{KEY}".encode()).decode()
        self.assertEqual(t.calls[0]["headers"]["Authorization"], expected)
        self.assertNotIn("Python-urllib", t.calls[0]["headers"]["User-Agent"])

    def test_activity_streams_and_wellness_paths(self):
        t = FakeTransport([(200, {}, {"id": "i9"}), (200, {}, []), (200, {}, [])])
        run_cli(["activity", "i9", "--intervals"], t)
        run_cli(["streams", "i9", "--types", "heartrate,altitude"], t)
        run_cli(["wellness", "--oldest", "2026-11-01"], t)
        self.assertEqual(parsed(t.calls[0]), ("/api/v1/activity/i9", {"intervals": "true"}))
        self.assertEqual(parsed(t.calls[1]), ("/api/v1/activity/i9/streams.json", {"types": "heartrate,altitude"}))
        self.assertEqual(parsed(t.calls[2]), ("/api/v1/athlete/0/wellness.json", {"oldest": "2026-11-01"}))

    def test_retries_after_429(self):
        slept = []
        t = FakeTransport([(429, {"Retry-After": "2"}, b""), (200, {}, [])])
        client = icu.Client(KEY, transport=t, sleep=slept.append)
        self.assertEqual(client.events("2026-12-07", "2026-12-13"), [])
        self.assertEqual(slept, [2.0])
        self.assertEqual(len(t.calls), 2)

    def test_http_error_exits_1_without_leaking_key(self):
        t = FakeTransport([(401, {}, b'{"error":"unauthorized"}')])
        code, out, err = run_cli(["wellness", "--oldest", "2026-11-01"], t)
        self.assertEqual(code, 1)
        self.assertIn("401", err)
        self.assertNotIn(KEY, err + out)


class WriteTests(unittest.TestCase):
    def write_event(self, event):
        d = tempfile.mkdtemp()
        p = Path(d) / "event.json"
        p.write_text(json.dumps(event))
        return str(p)

    EVENT = {"category": "WORKOUT", "start_date_local": "2026-12-09", "type": "Run",
             "name": "Tempo", "external_id": "2026-W50-wed-tempo"}

    def test_create_lists_day_first_then_posts(self):
        t = FakeTransport([(200, {}, [{"id": 5, "external_id": "other"}]), (200, {}, {"id": 77})])
        code, out, _ = run_cli(["create-event", self.write_event(self.EVENT)], t)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"id": 77})
        self.assertEqual(parsed(t.calls[0]),
                         ("/api/v1/athlete/0/events", {"oldest": "2026-12-09", "newest": "2026-12-09"}))
        self.assertEqual(t.calls[1]["method"], "POST")
        self.assertEqual(t.calls[1]["body"]["start_date_local"], "2026-12-09T00:00:00")

    def test_create_refuses_duplicate_external_id(self):
        t = FakeTransport([(200, {}, [{"id": 5, "external_id": "2026-W50-wed-tempo"}])])
        code, out, err = run_cli(["create-event", self.write_event(self.EVENT)], t)
        self.assertEqual(code, 3)
        self.assertIn("DUPLICATE", err)
        self.assertEqual(len(t.calls), 1)  # no POST

    def test_create_requires_external_id(self):
        event = dict(self.EVENT)
        del event["external_id"]
        t = FakeTransport([])
        code, _, err = run_cli(["create-event", self.write_event(event)], t)
        self.assertEqual(code, 2)
        self.assertIn("external_id", err)
        self.assertEqual(t.calls, [])

    def test_update_puts_by_id(self):
        t = FakeTransport([(200, {}, {"id": 77})])
        code, _, _ = run_cli(["update-event", "77", self.write_event(self.EVENT)], t)
        self.assertEqual(code, 0)
        self.assertEqual(t.calls[0]["method"], "PUT")
        self.assertEqual(parsed(t.calls[0])[0], "/api/v1/athlete/0/events/77")


class KeyTests(unittest.TestCase):
    def test_env_wins(self):
        self.assertEqual(icu.load_key(env={"INTERVALS_API_KEY": " abc "}), "abc")

    def test_key_file_inside_workspace_refused(self):
        with tempfile.TemporaryDirectory() as ws:
            key = Path(ws) / "sub" / "intervals.key"
            key.parent.mkdir()
            key.write_text("abc")
            with self.assertRaises(icu.UsageError):
                icu.load_key(str(key), env={}, cwd=ws)

    def test_key_file_outside_workspace_read(self):
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as ws:
            key = Path(home) / "intervals.key"
            key.write_text("abc\n")
            self.assertEqual(icu.load_key(str(key), env={}, cwd=ws), "abc")

    def test_missing_key_exits_2(self):
        with tempfile.TemporaryDirectory() as home:
            code, _, err = run_cli(["--key-file", str(Path(home) / "none.key"), "check"],
                                   FakeTransport([]), env={})
        self.assertEqual(code, 2)
        self.assertIn("INTERVALS_API_KEY", err)


if __name__ == "__main__":
    unittest.main()
