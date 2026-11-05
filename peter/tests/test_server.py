"""Wrapper server tests: python3.13 -I -m unittest discover -s peter/tests (from the repo, no network)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parent.parent / "server.py"


def load():
    spec = importlib.util.spec_from_file_location("mtts_server", SERVER)
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    return srv


class SaveRing(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.srv = load()
        d = Path(self.tmp.name)
        self.srv.STATE, self.srv.SAVES, self.srv.SAVE_SLOTS = d, d / "saves", 3

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, i):
        return self.srv.add_save("iPad", "mtts-chapters-1", json.dumps({"i": i}))

    def test_quick_changes_replace_the_newest_slot(self):
        ids = {self.add(i)["id"] for i in range(4)}
        self.assertEqual(len(ids), 1)

    def test_the_ring_never_grows_past_its_slots(self):
        self.srv.SAVE_EVERY = 0
        for i in range(8):
            self.add(i)
        self.assertEqual(len(list(self.srv.SAVES.glob("*.json"))), 3)
        newest = self.srv.list_saves()[0]
        self.assertEqual(json.loads(json.loads((self.srv.SAVES / f"{newest['id']}.json").read_text())["data"]),
                         {"i": 7})

    def test_unchanged_save_is_skipped(self):
        self.add(1)
        self.assertFalse(self.add(1)["saved"])

    def test_bad_key_and_oversize_are_refused(self):
        with self.assertRaises(ValueError):
            self.srv.add_save("iPad", "other", "{}")
        with self.assertRaises(ValueError):
            self.srv.add_save("iPad", "mtts-chapters-1", "x" * 5_000_001)


class Caller(unittest.TestCase):
    def check(self, headers):
        srv = load()
        h = srv.Handler.__new__(srv.Handler)
        h.headers = headers
        return h._caller_ok()

    def test_mac_calls_need_nothing(self):
        self.assertTrue(self.check({"Host": "127.0.0.1:42200"}))

    def test_tailnet_calls_need_peters_login(self):
        host = "jaunt.tailc02ac4.ts.net:42200"
        self.assertTrue(self.check({"Host": host, "X-Forwarded-For": "100.1.2.3",
                                    "Tailscale-User-Login": "peter@beard.blue"}))
        self.assertFalse(self.check({"Host": host, "X-Forwarded-For": "100.1.2.3"}))
        self.assertFalse(self.check({"Host": host, "X-Forwarded-For": "100.1.2.3",
                                     "Tailscale-User-Login": "someone@else.com"}))
        # a tailnet caller naming the Mac's own Host is still seen as tailnet (serve adds X-Forwarded-For)
        self.assertFalse(self.check({"Host": "127.0.0.1:42200", "X-Forwarded-For": "100.1.2.3"}))


if __name__ == "__main__":
    unittest.main()


class ErrorReports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.srv = load()
        d = Path(self.tmp.name)
        self.srv.STATE, self.srv.REQUESTS = d, d / "requests.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def lines(self):
        return [json.loads(x) for x in self.srv.REQUESTS.read_text().splitlines()]

    def test_one_error_files_one_request_to_the_app(self):
        rid = self.srv.report_error("Update failed: boom", {"endpoint": "POST /api/update", "status": 500,
                                                             "device": "iPad", "stack": "x" * 5000})["id"]
        (r,) = self.lines()
        self.assertEqual((r["id"], r["to"], r["event"]), (rid, "Mightier than the Sword app", "request"))
        self.assertTrue(r["text"].startswith("Error: Update failed: boom\n"))
        self.assertIn("Endpoint: POST /api/update", r["text"])
        self.assertLess(len(r["text"]), 3000)               # the stack is trimmed to 2 KB

    def test_the_same_error_within_ten_minutes_adds_seen_again(self):
        a = self.srv.report_error("Couldn't restore: gone")["id"]
        b = self.srv.report_error("Couldn't restore: gone")
        self.assertEqual((b["id"], b["seen_again"]), (a, 2))
        self.assertEqual([x["event"] for x in self.lines()], ["request", "seen_again"])
        self.assertEqual(len(self.srv.app_requests()), 1)

    def test_an_empty_error_is_refused(self):
        with self.assertRaises(ValueError):
            self.srv.report_error("   ")
