"""Exercise the shared entry point with connector replies and an isolated gws double."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


GWS = '''#!/usr/bin/env python3
import json, os, sys
from datetime import date, timedelta
method = " ".join(sys.argv[1:-2])
p = json.loads(sys.argv[-1])
case = os.environ["CASE"]

def item(id, name, kind="folder"):
    return dict(id=id, name=name, mimeType="application/vnd.google-apps." + kind)

if method == "drive files list":
    folder = p["q"].split("'")[1]
    if case == "denied":
        sys.exit("invalid_grant")
    if folder == "root" and not p.get("pageToken"):
        print(json.dumps(dict(files=[], nextPageToken="next")))
        sys.exit()
    files = {
        "root": [item("a", "2026"), item("b", "2027"), item("skip", "other")],
        "a": [item("old", "2025 Year-end Reflections & Charter for 2026", "document"),
              item("s1", "Weekly to-do list 2026", "spreadsheet"), item("d1", "Daily logs")],
        "b": [item("s2", "Weekly to-do list 2027", "spreadsheet"), item("d2", "Daily logs")],
        "d1": [item("dec", "Dec daily log 2026", "document")],
        "d2": [] if case == "missing" else [item("jan", "Jan daily log 2027", "document")]
    }[folder]
    if folder == "a" and case != "missing":
        files.append(item("new", "2026 Year-end Reflections & Charter for 2027", "document"))
    result = dict(files=files)
elif method == "docs documents get":
    assert p["includeTabsContent"]
    title = {"jan":"Jan 1 - day", "dec":"Dec 31 - day"}.get(p["documentId"], "Tab 1")
    run = dict(textRun=dict(content=title+"\\nbody"))
    if case == "empty" and p["documentId"] == "new":
        run = dict(textRun=dict(content=""))
    result = dict(tabs=[dict(title=title, documentTab=dict(body=dict(content=[dict(paragraph=dict(elements=[run]))])))])
elif method == "sheets spreadsheets get":
    days = [(date(2026,12,28)-i*timedelta(weeks=1)).strftime("%d-%m-%Y") for i in range(13)]
    if case == "missing":
        days.pop(0)
    if p["spreadsheetId"]=="s2":
        days = ["04-01-2027"] + (["28-12-2026"] if case in ("conflict","copy") else [])
    result = dict(sheets=[dict(properties=dict(title=d, sheetId=i)) for i,d in enumerate(days+["Other"])])
elif method == "sheets spreadsheets values batchGet":
    source = "s1" if case=="copy" else p["spreadsheetId"]
    result = dict(valueRanges=[dict(values=[["Task"]] if "04-01-2027" in r and case!="filled" else
                        [["Task"], [source]]) for r in p["ranges"]])
else:
    raise AssertionError(method)
print(json.dumps(result))
'''


class Sources(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        scripts = self.root / ".claude/scripts"
        scripts.mkdir(parents=True)
        for name in ("fetch-coach-sources.sh", "fetch_coach_sources.py"):
            shutil.copy(Path(__file__).resolve().parents[1] / name, scripts)
        (self.root / ".env").write_text("export WEEKLY_COACH_REFLECTIONS_ROOT_ID=root\n")
        (self.root / "gws").write_text(GWS)
        (self.root / "gws").chmod(0o700)

    def host(self, *args, replies=()):
        # A tripwire fails the test even if the helper ignores a gws error.
        (self.root / "gws").write_text("#!/bin/sh\ntouch unwanted-gws\nexit 1\n")
        r = subprocess.run(["bash", ".claude/scripts/fetch-coach-sources.sh", *args],
                           input="".join(json.dumps(reply) + "\n" for reply in replies),
                           cwd=self.root, capture_output=True, text=True,
                           env=dict(PATH=f"{self.root}:{os.environ['PATH']}"))
        self.assertFalse((self.root / "unwanted-gws").exists())
        return r

    def test_plan_needs_no_google_login(self):
        plan = json.loads(self.host("--as-of", "2027-01-04").stdout)
        self.assertEqual(plan["review_week"], "2026-W53")
        self.assertEqual(plan["sheet"]["weeks"]["2027-01-04"], "planned")
        self.assertEqual(plan["months"], ["2026-10", "2026-11", "2026-12", "2027-01"])
        self.assertNotIn("sheet", json.loads(self.host("--plan", "--daily", "2026-12-30", "2027-01-03").stdout))

    def test_connector_errors_stay_errors(self):
        for i, replies in enumerate(([], [{"error": "403"}], [{"incompleteSearch": True, "files": []}], [{}])):
            r = self.host("--connector", "--out", f"failed{i}",
                          replies=replies)
            self.assertNotEqual(r.returncode, 0)
            self.assertNotIn("manifest.json", r.stdout)
        self.assertFalse(list(self.root.rglob("manifest.json")))
        self.assertNotEqual(self.host("--gws", "--connector").returncode, 0)

    def test_connector_and_gws_agree(self):
        def item(id, title, kind="folder"):
            return dict(id=id, title=title, mime_type="application/vnd.google-apps." + kind)

        def doc(title):
            return dict(tabs=[dict(title=title, body=dict(content=[
                dict(paragraph=dict(elements=[dict(textRun=dict(content=title+"\nbody"))]))]))])

        def sheet(dates):
            return dict(sheets=[dict(properties=dict(title=d, sheetId=i, gridProperties=dict(
                rowCount=1000, columnCount=33))) for i, d in enumerate(dates)])

        old = self.fetch("full", "--as-of", "2027-01-04")
        tabs = json.loads(Path(old["sheet"]["tabs_json"]).read_text())
        replies = [
            dict(files=[], next_page_token="next"),
            dict(files=[item("a", "2026"), item("b", "2027")]),
            dict(files=[item("s1", "Weekly to-do list 2026", "spreadsheet"),
                        item("new", "2026 Year-end Reflections & Charter for 2027", "document"),
                        item("d1", "Daily logs")]),
            dict(files=[item("s2", "Weekly to-do list 2027", "spreadsheet"), item("d2", "Daily logs")]),
            doc("Tab 1"), sheet([t["name"] for t in tabs[:-1]]),
            dict(valueRanges=[dict(values=[["Task"], ["s1"]]) for t in tabs[:-1]]),
            sheet(["04-01-2027"]), dict(valueRanges=[dict(values=[["Task"]])]),
            dict(files=[item("dec", "Dec daily log 2026", "document")]), doc("Dec 31 - day"),
            dict(files=[item("jan", "Jan daily log 2027", "document")]), doc("Jan 1 - day"),
        ]
        result = self.host("--connector", "--out", "native", "--as-of", "2027-01-04", replies=replies)
        self.assertEqual(result.returncode, 0, result.stderr)
        *requests, path = result.stdout.splitlines()
        self.assertEqual(json.loads(requests[1])["args"]["page_token"], "next")
        self.assertEqual(json.loads(requests[6])["args"]["ranges"][0]["range"], "A1:AG1000")
        new = json.loads(Path(path).read_text())
        self.assertEqual(new["source"], "connector")
        self.assertEqual(old["source"], "gws")
        for path in (self.root / "out").rglob("*"):
            if path.is_file():
                other = self.root / "native" / path.relative_to(self.root / "out")
                self.assertEqual(path.read_text().replace(old["out_dir"], new["out_dir"]).replace(
                    '"source": "gws"', '"source": "connector"'), other.read_text())

        result = self.host("--connector", "--out", "journal", "--daily", "2026-12-31", "2027-01-01",
                           replies=replies[:4] + replies[-4:])
        self.assertEqual(result.returncode, 0, result.stderr)
        *requests, path = result.stdout.splitlines()
        self.assertEqual({json.loads(r)["tool"] for r in requests}, {"list_folder_page", "get_document"})
        self.assertEqual(json.loads(Path(path).read_text())["daily"]["missing_dates"], [])

    def fetch(self, case, *args):
        result = subprocess.run(["bash", ".claude/scripts/fetch-coach-sources.sh", "--gws",
                                 "--out", "out", *args], cwd=self.root, text=True,
                                capture_output=True, env=dict(PATH=f"{self.root}:{os.environ['PATH']}", CASE=case))
        if case == "denied":
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            self.assertIn("invalid_grant", result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        path = self.root / "out/manifest.json"
        self.assertEqual(str(path.resolve()), result.stdout.strip())
        return json.loads(path.read_text())

    def test_january(self):
        m = self.fetch("full", "--as-of", "2027-01-04")
        self.assertEqual((m["review_week"], m["plan_week"]), ("2026-W53", "2027-W01"))
        self.assertEqual(m["charter"]["doc_id"], "new")
        self.assertEqual(m["start"], "2026-10-06")
        self.assertEqual(m["sheet"]["missing_weeks"], [])
        tabs = json.loads(Path(m["sheet"]["tabs_json"]).read_text())
        self.assertEqual([t["date"] for t in tabs if t["role"] == "history"], m["sheet"]["episodic"])
        self.assertEqual((tabs[-1]["role"], tabs[-1]["status"]), ("planned", "blank"))
        self.assertEqual(m["sheet"]["cadence"][-1], "2026-11-23")
        self.assertEqual(len(m["daily"]["missing_dates"]), 88)
        for item in [m["charter"], *tabs, *json.loads(Path(m["daily"]["docs_json"]).read_text())]:
            if item["path"]:
                path = Path(item["path"])
                self.assertEqual(path.stat().st_size, item["bytes"])
                self.assertEqual(path.stat().st_mode & 0o077, 0)

    def test_history_in_two_spreadsheets(self):
        m = self.fetch("filled", "--as-of", "2027-01-11")
        tabs = json.loads(Path(m["sheet"]["tabs_json"]).read_text())
        self.assertEqual(m["sheet"]["missing_weeks"], [])
        self.assertEqual([(t["sheet_id"], t["gid"]) for t in tabs[:2]], [("s2", "0"), ("s1", "0")])
        self.assertEqual(m["sheet"]["cadence"][:2], ["2027-01-04", "2026-12-28"])

    def test_identical_copies_count_once(self):
        m = self.fetch("copy", "--as-of", "2027-01-04")
        tabs = json.loads(Path(m["sheet"]["tabs_json"]).read_text())
        self.assertEqual([t["date"] for t in tabs].count("2026-12-28"), 1)
        self.assertEqual(len(tabs[0]["sources"]), 2)

    def test_iso_year_and_empty_charter(self):
        m = self.fetch("empty", "--as-of", "2025-12-29")
        self.assertEqual((m["review_week"], m["plan_week"]), ("2025-W52", "2026-W01"))
        self.assertEqual(m["charter"]["year"], 2026)

    def test_missing(self):
        m = self.fetch("missing", "--as-of", "2027-01-03")
        self.assertTrue(m["sunday_partial"])
        self.assertEqual(m["charter"]["doc_id"], "old")
        self.assertEqual(m["sheet"]["missing_weeks"], ["2026-12-28"])
        self.assertEqual(m["sheet"]["cadence"][0], "2026-12-28")
        self.assertIn("2027-01-01", m["daily"]["missing_dates"])

    def test_conflict(self):
        m = self.fetch("conflict", "--as-of", "2027-01-11")
        self.assertEqual(m["sheet"]["missing_weeks"], ["2027-01-04", "2026-12-28"])
        tabs = json.loads(Path(m["sheet"]["tabs_json"]).read_text())
        self.assertEqual(tabs[1]["status"], "conflict")

    def test_daily(self):
        m = self.fetch("full", "--daily", "2026-12-31", "2027-01-01")
        self.assertNotIn("sheet", m)
        self.assertNotIn("charter", m)
        self.assertEqual(m["daily"]["missing_dates"], [])

    def test_denied(self):
        self.fetch("denied", "--as-of", "2027-01-04")
