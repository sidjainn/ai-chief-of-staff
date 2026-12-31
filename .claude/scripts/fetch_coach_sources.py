"""Plan Reflections reads locally. Resolve host connector or optional gws replies identically."""
import argparse
import calendar
import csv
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

FOLDER = "application/vnd.google-apps.folder"
DOC = "application/vnd.google-apps.document"
SHEET = "application/vnd.google-apps.spreadsheet"
DAY = timedelta(days=1)
WEEK = 7 * DAY


def reflections_root():
    # Avoid evaluating .env or exporting unrelated credentials.
    key = "WEEKLY_COACH_REFLECTIONS_ROOT_ID"
    env = Path(__file__).resolve().parents[2] / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip().removeprefix("export ").strip() == key:
                parts = shlex.split(value, comments=True)
                return parts[0] if len(parts) == 1 else ""
    return os.environ.get(key, "")


def connector(tool, **args):
    """Exchange one JSON line each way. The host owns auth and performs the read."""
    print(json.dumps(dict(tool=tool, args=args)), flush=True)
    line = sys.stdin.readline()
    if not line:
        raise RuntimeError(f"No connector reply for {tool}")
    reply = json.loads(line)
    if not isinstance(reply, dict) or reply.get("error") or reply.get("isError"):
        raise RuntimeError(f"Connector read failed: {tool}")
    return reply.get("structuredContent", reply)


def gws(method, **params):
    result = subprocess.run(["gws", *method.split(), "--params", json.dumps(params)],
                            capture_output=True, text=True, timeout=90)
    if result.returncode:
        # The CLI may include private URLs in errors.
        reason = next((s for s in ("invalid_grant", "authError", "SERVICE_DISABLED",
                                   "insufficientPermissions", "403", "404", "429")
                       if s in result.stderr + result.stdout), "gws read unavailable")
        raise RuntimeError(f"{method} failed ({reason})")
    return json.loads(result.stdout)


def children(parent, read):
    token = None
    while True:
        if read is connector:
            page = read("list_folder_page", url=f"https://drive.google.com/drive/folders/{parent}",
                        page_size=1000, page_token=token)
            files = page["files"]
        else:
            params = dict(q=f"'{parent}' in parents and trashed=false", pageSize=1000,
                          fields="nextPageToken,incompleteSearch,files(id,name,mimeType)")
            if token:
                params["pageToken"] = token
            page = read("drive files list", **params)
            files = page.get("files", [])
        if page.get("incompleteSearch") or page.get("incomplete_search"):
            raise RuntimeError("Incomplete Drive listing")
        for f in files:
            yield dict(id=f["id"], name=f.get("title") or f["name"],
                       mimeType=f.get("mime_type") or f["mimeType"])
        token = page.get("next_page_token") or page.get("nextPageToken")
        if not token:
            break


def document(doc, read):
    if read is connector:
        result = read("get_document", document_id=doc["id"],
                      fields="tabs.tabProperties.tabId,tabs.tabProperties.title,tabs.documentTab.body.content,tabs.childTabs")
    else:
        result = read("docs documents get", documentId=doc["id"], includeTabsContent=True,
                      fields="tabs(tabId,title,documentTab(body(content)),childTabs)")

    def text(node):
        if isinstance(node, list):
            return "".join(map(text, node))
        if isinstance(node, dict):
            if "textRun" in node:
                return node["textRun"]["content"]
            return "".join(map(text, node.values()))
        return ""

    def visit(tabs):
        for tab in tabs:
            title = tab.get("tabProperties", tab).get("title", "")
            yield title, text(tab.get("documentTab", tab)["body"]["content"]).strip()
            yield from visit(tab.get("childTabs", []))

    return list(visit(result["tabs"]))


def write(path, data):
    path.write_text(data if isinstance(data, str) else json.dumps(data, indent=2), encoding="utf-8")
    return str(path)


def charter(files, out, read):
    choices = defaultdict(list)
    for f in files:
        match = re.search(r"\bcharter\s+(?:for\s+)?(\d{4})\b|\b(\d{4})\s+charter\b", f["name"], re.I)
        if f["mimeType"] == DOC and match:
            choices[int(match[1] or match[2])].append(f)
    for year in sorted(choices, reverse=True):
        versions = {}
        for f in sorted(choices[year], key=lambda item: item["id"]):
            body = "\n\n".join(t for _, t in document(f, read) if t)
            if body and body.strip() != f["name"].strip():
                versions[body] = f
        if len(versions) > 1:
            raise RuntimeError(f"Conflicting charters for {year}")
        if versions:
            body, f = versions.popitem()
            return dict(year=year, title=f["name"], doc_id=f["id"], folder_id=f["parent"],
                        path=write(out / "charter.txt", body), bytes=len(body.encode()))
    raise RuntimeError("No readable annual charter in Reflections")


def connector_ranges(sid, selected):
    # The native connector requires bounded cell ranges and at most 500k cells per call.
    ranges, cells = [], 0
    for _, tab in selected:
        grid = tab["gridProperties"]
        rows, cols = grid["rowCount"], grid["columnCount"]
        if rows * cols > 500_000:
            raise RuntimeError("Weekly tab exceeds the connector range limit")
        if cells + rows * cols > 500_000:
            yield from connector("get_spreadsheet_ranges", spreadsheet_id=sid, ranges=ranges)["valueRanges"]
            ranges, cells = [], 0
        cells += rows * cols
        end = ""
        while cols:
            cols, i = divmod(cols - 1, 26)
            end = chr(65 + i) + end
        ranges.append(dict(sheet_name=tab["title"], range=f"A1:{end}{rows}"))
    if ranges:
        yield from connector("get_spreadsheet_ranges", spreadsheet_id=sid, ranges=ranges)["valueRanges"]


def weekly(files, plan, out, read):
    roles = plan["weeks"]
    copies = defaultdict(list)
    trackers = []
    for f in files:
        if f["mimeType"] != SHEET or not re.search(r"\bweekly to[- ]?do\b", f["name"], re.I):
            continue
        sid = f["id"]
        trackers.append(dict(sheet_id=sid, title=f["name"], folder_id=f["parent"]))
        if read is connector:
            meta = read("get_spreadsheet_metadata", spreadsheet_id=sid, charts_only=True)
        else:
            meta = read("sheets spreadsheets get", spreadsheetId=sid, fields="sheets(properties(title,sheetId))")
        selected = []
        for sheet in meta["sheets"]:
            p = sheet["properties"]
            try:
                day = datetime.strptime(p["title"], "%d-%m-%Y").date().isoformat()
            except ValueError:
                continue
            if day in roles:
                selected.append((day, p))
        if not selected:
            continue
        if read is connector:
            values = list(connector_ranges(sid, selected))
        else:
            values = read("sheets spreadsheets values batchGet", spreadsheetId=sid,
                          ranges=[f"'{p['title']}'" for _, p in selected])["valueRanges"]
        if len(values) != len(selected):
            raise RuntimeError("Incomplete Sheets response")
        for (day, p), data in zip(selected, values):
            rows = data.get("values", [])
            info = dict(name=p["title"], gid=str(p["sheetId"]), sheet_id=sid,
                        date=day, role=roles[day])
            copies[day].append((info, rows))

    tabs, missing = [], []
    for day in roles:
        choices = copies[day]
        populated = [(info, rows) for info, rows in choices if any(
            str(v).strip() for row in rows[1:] for v in row)]
        if not populated:
            status = "blank" if choices else "missing"
        elif any(rows[1:] != populated[0][1][1:] for _, rows in populated):
            status = "conflict"
        else:
            status = "ok"
        if status != "ok" and roles[day] == "history":
            missing.append(day)
        if not choices:
            continue
        info, rows = (populated or choices)[0]
        path = out / "sheet" / f"{day}.csv"
        if status == "ok":
            with path.open("w", newline="", encoding="utf-8") as stream:
                csv.writer(stream).writerows(rows)
        tabs.append(dict(info, status=status, path=str(path) if status == "ok" else None,
                         bytes=path.stat().st_size if status == "ok" else 0,
                         sources=[(i["sheet_id"], i["gid"]) for i, _ in choices]))
    return dict(plan, trackers=trackers, tabs_json=write(out / "sheet/_tabs.json", tabs),
                missing_weeks=missing)


def journals(files, first, last, out, read):
    days = [first + i * DAY for i in range((last - first).days + 1)]
    months = sorted({(d.year, d.month) for d in days})
    folders = [f for f in files if f["mimeType"] == FOLDER and f["name"].lower() == "daily logs"]
    docs, entries = [], defaultdict(dict)
    for folder in folders:
        for doc in children(folder["id"], read):
            if doc["mimeType"] != DOC:
                continue
            for y, m in months:
                month = f"(?:{calendar.month_abbr[m]}|{calendar.month_name[m]})"
                if not re.fullmatch(fr"{month} daily logs? {y}", doc["name"].strip(), re.I):
                    continue
                key = f"{y}-{m:02}"
                info = dict(title=doc["name"], id=doc["id"], folder_id=folder["id"],
                            month=key, dates=[], path=None, bytes=0)
                docs.append(info)
                for title, body in document(doc, read):
                    match = re.match(fr"{month}\s+(\d{{1,2}})\b", title, re.I)
                    if not match:
                        match = re.match(fr"{month}\s+(\d{{1,2}})\b", body, re.I)
                    if not match or not body or body == title:
                        continue
                    day = f"{key}-{int(match[1]):02}"
                    if str(first) <= day <= str(last):
                        entries[day][body] = len(docs) - 1
    by_doc = defaultdict(list)
    for d in days:
        versions = entries[str(d)]
        if len(versions) == 1:
            body, idx = next(iter(versions.items()))
            docs[idx]["dates"].append(str(d))
            by_doc[idx].append(f"{d}\n{body}")
    for idx, sections in by_doc.items():
        doc = docs[idx]
        body = "\n\n".join(sections)
        doc.update(path=write(out / "daily" / f"{doc['month']}-{idx}.txt", body),
                   bytes=len(body.encode()))
    return dict(docs_json=write(out / "daily/_docs.json", docs),
                folder_ids=[f["id"] for f in folders],
                missing_dates=[str(d) for d in days if len(entries[str(d)]) != 1],
                conflicts=[d for d, versions in entries.items() if len(versions) > 1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--plan", action="store_true", help="Print dates and the private root only (default)")
    source.add_argument("--connector", action="store_true", help="Use the host's JSON-line connector replies")
    source.add_argument("--gws", action="store_true", help="Explicit fallback using an existing gws sign-in")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(ZoneInfo("Asia/Kolkata")).date())
    group.add_argument("--daily", nargs=2, type=date.fromisoformat, metavar=("START", "END"))
    args = parser.parse_args()
    root = reflections_root()
    if not re.fullmatch(r"[\w-]+", root):
        parser.error("Set WEEKLY_COACH_REFLECTIONS_ROOT_ID in .env")
    today = args.as_of
    monday = today - today.weekday() * DAY if today.weekday() != 6 else today + DAY
    first, last = args.daily or (monday - 90 * DAY, monday - DAY)
    if first > last:
        parser.error("Daily range must be chronological")
    start_year = first.year if args.daily else (monday - 13 * WEEK).year
    end_year = last.year if args.daily else (monday + 27 * DAY).year
    plan = dict(root_id=root, start=str(first), end=str(last), years=list(range(start_year, end_year + 1)),
                months=sorted({str(first + i * DAY)[:7] for i in range((last - first).days + 1)}))
    if not args.daily:
        prior = [str(monday - i * WEEK) for i in range(1, 13)]
        roles = dict.fromkeys(prior, "history")
        roles[str(monday - 13 * WEEK)] = "quarter"
        roles.update({str(monday + i * WEEK): "planned" for i in range(4)})
        plan.update(as_of=str(today), plan_week=monday.strftime("%G-W%V"),
                    review_week=(monday - WEEK).strftime("%G-W%V"), review_start=prior[0],
                    sunday_partial=today == last, state_start=str(monday - 14 * DAY),
                    sheet=dict(cadence=prior[:6], episodic=prior, weeks=roles))
    if not (args.connector or args.gws):
        print(json.dumps(plan))
        return
    read = connector if args.connector else gws
    out = args.out.resolve() if args.out else Path(tempfile.mkdtemp(prefix="weekly-coach-"))
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("--out must be empty")
    (out / "daily").mkdir()
    files = []
    for folder in children(root, read):
        if folder["mimeType"] != FOLDER or not re.fullmatch(r"\d{4}", folder["name"]):
            continue
        relevant = int(folder["name"]) in plan["years"]
        if relevant or not args.daily:
            for f in children(folder["id"], read):
                if relevant or f["mimeType"] == DOC:
                    files.append(dict(f, parent=folder["id"]))
    manifest = dict(plan, out_dir=str(out), source=read.__name__)
    if not args.daily:
        (out / "sheet").mkdir()
        manifest.update(charter=charter(files, out, read), sheet=weekly(files, plan["sheet"], out, read))
    manifest["daily"] = journals(files, first, last, out, read)
    print(write(out / "manifest.json", manifest))


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as error:
        sys.exit(f"[fetch-coach] {error}")
    except (KeyError, TypeError, AttributeError):
        sys.exit("[fetch-coach] Incomplete source response")
