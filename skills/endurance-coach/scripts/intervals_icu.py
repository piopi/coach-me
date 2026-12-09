#!/usr/bin/env python3
"""Minimal intervals.icu API client for terminal agents (personal API key), stdlib only.

    python3 -I scripts/intervals_icu.py check                              # test pull: who am I, newest activity
    python3 -I scripts/intervals_icu.py activities --oldest 2025-12-01 [--newest 2026-01-01] [--limit 200]
    python3 -I scripts/intervals_icu.py activity i12345 [--intervals]
    python3 -I scripts/intervals_icu.py streams i12345 [--types heartrate,velocity_smooth,altitude]
    python3 -I scripts/intervals_icu.py wellness --oldest 2026-11-01 [--newest 2026-11-30]
    python3 -I scripts/intervals_icu.py events --oldest 2026-12-07 --newest 2026-12-13 [--category WORKOUT]
    python3 -I scripts/intervals_icu.py create-event EVENT.json            # refuses a duplicate push key (external_id)
    python3 -I scripts/intervals_icu.py update-event 98765 EVENT.json

Output is JSON on stdout. EVENT.json is one intervals.icu event object, e.g.
{"category": "WORKOUT", "start_date_local": "2026-12-09T00:00:00", "type": "Run",
 "name": "Tempo 3x10", "description": "- 15m Z2\\n- 3x\\n  - 10m Z3\\n  - 2m Z1",
 "external_id": "2026-W50-wed-tempo"}
"external_id" is the push key we send, <week>-<session id>. The event "id" intervals.icu
returns is the connector's id: store that one as watch.external_id in week.json.
A .zwo workout can ride along as "filename" + "file_contents".

The key never enters the workspace: it is read from the INTERVALS_API_KEY environment
variable, else from --key-file (default ~/.config/endurance-coach/intervals.key), and a key
file inside the current directory is refused. The key is never printed or logged.
Athlete id defaults to 0 (the key's own athlete).

Exit codes: 0 ok, 1 API or network error, 2 bad usage or no key, 3 duplicate refused.
"""
import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://intervals.icu/api/v1"
DEFAULT_KEY_FILE = Path("~/.config/endurance-coach/intervals.key").expanduser()
# Cloudflare in front of intervals.icu blocks the default Python-urllib user agent.
USER_AGENT = "endurance-coach/1 (+https://github.com/piopi/endurance-coach)"


class ApiError(Exception):
    pass


class UsageError(Exception):
    pass


def load_key(key_file=None, env=None, cwd=None):
    """Return the API key from the environment or a key file outside the working directory."""
    env = os.environ if env is None else env
    if env.get("INTERVALS_API_KEY", "").strip():
        return env["INTERVALS_API_KEY"].strip()
    path = Path(key_file).expanduser() if key_file else DEFAULT_KEY_FILE
    cwd = Path(cwd or os.getcwd()).resolve()
    resolved = path.resolve()
    if resolved == cwd or cwd in resolved.parents:
        raise UsageError(f"key file {path} is inside the working directory; move it outside the "
                         f"workspace (default {DEFAULT_KEY_FILE}) or set INTERVALS_API_KEY")
    if not path.is_file():
        raise UsageError("no API key: set INTERVALS_API_KEY or put the key in "
                         f"{DEFAULT_KEY_FILE} (intervals.icu > Settings > Developer Settings)")
    key = path.read_text().strip()
    if not key:
        raise UsageError(f"key file {path} is empty")
    return key


def urllib_transport(method, url, headers, body):
    """Send one request; return (status, headers dict, body bytes). Tests replace this."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers or {}), err.read()
    except urllib.error.URLError as err:
        raise ApiError(f"network error: {err.reason}") from None


class Client:
    def __init__(self, key, athlete="0", transport=urllib_transport, sleep=time.sleep, retries=3):
        token = base64.b64encode(f"API_KEY:{key}".encode()).decode()
        self._auth = f"Basic {token}"
        self.athlete = str(athlete)
        self.transport = transport
        self.sleep = sleep
        self.retries = retries

    def request(self, method, path, params=None, payload=None):
        url = BASE + path
        query = {k: v for k, v in (params or {}).items() if v is not None}
        if query:
            url += "?" + urllib.parse.urlencode(query)
        headers = {"Authorization": self._auth, "User-Agent": USER_AGENT, "Accept": "application/json"}
        body = None
        if payload is not None:
            body = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        for attempt in range(self.retries + 1):
            status, resp_headers, data = self.transport(method, url, headers, body)
            if status == 429 and attempt < self.retries:
                wait = resp_headers.get("Retry-After") or resp_headers.get("retry-after") or "5"
                self.sleep(min(float(wait), 120.0))
                continue
            break
        if status >= 400:
            detail = data.decode("utf-8", "replace")[:300] if data else ""
            hint = {401: " (key wrong or revoked)", 403: " (key lacks access)", 404: " (not found)",
                    429: " (rate limited: 10/s, 2,500 per 15 min, 5,000 per day)"}.get(status, "")
            raise ApiError(f"{method} {path} -> HTTP {status}{hint} {detail}".rstrip())
        if not data:
            return None
        try:
            return json.loads(data)
        except ValueError:
            return data.decode("utf-8", "replace")

    def _a(self, suffix=""):
        return f"/athlete/{urllib.parse.quote(self.athlete)}{suffix}"

    # reads
    def athlete_profile(self):
        return self.request("GET", self._a())

    def activities(self, oldest, newest=None, limit=None):
        return self.request("GET", self._a("/activities"),
                            {"oldest": oldest, "newest": newest, "limit": limit})

    def activity(self, activity_id, intervals=False):
        return self.request("GET", f"/activity/{urllib.parse.quote(activity_id)}",
                            {"intervals": "true" if intervals else None})

    def streams(self, activity_id, types=None):
        return self.request("GET", f"/activity/{urllib.parse.quote(activity_id)}/streams.json",
                            {"types": types})

    def wellness(self, oldest, newest=None):
        return self.request("GET", self._a("/wellness.json"), {"oldest": oldest, "newest": newest})

    def events(self, oldest, newest=None, category=None):
        return self.request("GET", self._a("/events"),
                            {"oldest": oldest, "newest": newest, "category": category})

    # writes
    def find_duplicate(self, event):
        """Return an existing event on the same day with the same external_id, else None."""
        ext = event.get("external_id")
        if not ext:
            return None
        day = str(event["start_date_local"])[:10]
        for existing in self.events(day, day) or []:
            if existing.get("external_id") == ext:
                return existing
        return None

    def create_event(self, event):
        check_event(event)
        dup = self.find_duplicate(event)
        if dup is not None:
            return {"duplicate": True, "id": dup.get("id"), "external_id": dup.get("external_id")}
        return self.request("POST", self._a("/events"), {"upsertOnUid": "false"}, event)

    def update_event(self, event_id, event):
        return self.request("PUT", self._a(f"/events/{urllib.parse.quote(str(event_id))}"), None, event)


def check_event(event):
    if not isinstance(event, dict):
        raise UsageError("event file must hold one JSON object")
    missing = [k for k in ("category", "start_date_local", "name") if not event.get(k)]
    if missing:
        raise UsageError("event is missing " + ", ".join(missing))
    if "T" not in str(event["start_date_local"]):
        event["start_date_local"] = f"{event['start_date_local']}T00:00:00"
    if not event.get("external_id"):
        raise UsageError("event needs an external_id, the push key <week>-<session id>, so re-sends update "
                         "instead of duplicating")


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError) as err:
        raise UsageError(f"cannot read {path}: {err}") from None


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split("\n\n", 1)[1])
    ap.add_argument("--key-file", help=f"file holding the API key, outside the workspace (default {DEFAULT_KEY_FILE})")
    ap.add_argument("--athlete", default="0", help="athlete id (default 0 = the key's athlete)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="test pull: athlete name and newest activity of the last 30 days")
    p = sub.add_parser("activities", help="list activities in a date range, newest first")
    p.add_argument("--oldest", required=True, help="YYYY-MM-DD")
    p.add_argument("--newest", help="YYYY-MM-DD (default now)")
    p.add_argument("--limit", type=int)
    p = sub.add_parser("activity", help="one activity's detail")
    p.add_argument("id")
    p.add_argument("--intervals", action="store_true", help="include laps/intervals")
    p = sub.add_parser("streams", help="one activity's time series")
    p.add_argument("id")
    p.add_argument("--types", help="comma list, e.g. time,heartrate,velocity_smooth,altitude,distance")
    p = sub.add_parser("wellness", help="daily wellness rows: sleep, HRV, resting HR, weight")
    p.add_argument("--oldest", required=True)
    p.add_argument("--newest")
    p = sub.add_parser("events", help="calendar events (planned workouts, notes) in a date range")
    p.add_argument("--oldest", required=True)
    p.add_argument("--newest")
    p.add_argument("--category", help="e.g. WORKOUT, NOTE, RACE_A")
    p = sub.add_parser("create-event", help="create one planned workout; refuses a same-day event with the same push key (external_id = <week>-<session id>); store the returned id as watch.external_id")
    p.add_argument("file")
    p = sub.add_parser("update-event", help="update an existing event by its intervals.icu id (the stored watch.external_id)")
    p.add_argument("id")
    p.add_argument("file")
    return ap


def run(args, client):
    if args.cmd == "check":
        me = client.athlete_profile() or {}
        since = time.strftime("%Y-%m-%d", time.localtime(time.time() - 30 * 86400))
        acts = client.activities(since, limit=1) or []
        newest = acts[0] if acts else None
        return 0, {"athlete": me.get("name") or me.get("firstname"), "id": me.get("id"),
                   "newest_activity": newest and {k: newest.get(k) for k in
                                                  ("id", "start_date_local", "type", "name", "distance")}}
    if args.cmd == "activities":
        return 0, client.activities(args.oldest, args.newest, args.limit)
    if args.cmd == "activity":
        return 0, client.activity(args.id, args.intervals)
    if args.cmd == "streams":
        return 0, client.streams(args.id, args.types)
    if args.cmd == "wellness":
        return 0, client.wellness(args.oldest, args.newest)
    if args.cmd == "events":
        return 0, client.events(args.oldest, args.newest, args.category)
    if args.cmd == "create-event":
        result = client.create_event(read_json(args.file))
        if isinstance(result, dict) and result.get("duplicate"):
            print(f"DUPLICATE: event {result['id']} already has external_id {result['external_id']} "
                  "on that day; use update-event", file=sys.stderr)
            return 3, result
        return 0, result
    if args.cmd == "update-event":
        return 0, client.update_event(args.id, read_json(args.file))
    raise UsageError(f"unknown command {args.cmd}")


def main(argv=None, transport=urllib_transport, env=None):
    args = build_parser().parse_args(argv)
    try:
        client = Client(load_key(args.key_file, env), args.athlete, transport)
        code, out = run(args, client)
    except UsageError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    except ApiError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
