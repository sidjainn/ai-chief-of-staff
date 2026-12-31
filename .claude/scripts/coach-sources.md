# Read Reflections

Use the current host's signed-in Google Drive, Docs and Sheets tools. Journal-only runs need Drive and Docs. Discover the available read tools by capability, including MCP and native connectors. Keep all reads inside the configured Reflections root. Never ask for a second login or change access.

## Choose the source

1. Prefer the connector. If the host can pass structured replies to a local process, use the connector protocol below. Otherwise call the same tools directly with the local date plan. A shell cannot use the host's sign-in on its own.
2. A denied read, incomplete listing, failed tool or unclear result is a gap. Retry a transient error once. Report the affected source if unresolved. Never switch accounts, infer an empty folder from a failure or retry through public URLs or the CLI.
3. Only when the required connector is absent and an authorised read-only `gws` setup is already available, use `--gws` with the same dates. Otherwise follow the calling skill's missing-source rule. Never start an authentication flow.

## Dates and discovery

Run from the repository root. The local plan reads only the configured root ID and computes dates in Asia/Kolkata. It needs Python 3.9+ and makes no Google calls. Keep its output private.

```bash
bash .claude/scripts/fetch-coach-sources.sh --plan
bash .claude/scripts/fetch-coach-sources.sh --plan --daily "$START" "$END"
```

Use the first command for weekly coaching. Add `--as-of YYYY-MM-DD` for an explicit date. Sunday plans tomorrow and flags Sunday as partial. Other days plan the week containing the date. Use the second command only for daily notes, with inclusive IST dates.

- List direct children of `root_id` and follow every page token, including empty pages. Inspect four-digit year folders. For weekly coaching check all years for annual charters. Restrict trackers and Daily logs to `years`. For daily notes skip all other years, charters and spreadsheets.
- For a weekly run, match annual Docs named “Charter for YYYY”, “Charter YYYY” or “YYYY Charter”, including combined year-end documents. Use the highest charter year with content beyond its title. A draft qualifies. Fall back to the latest older charter if the newer one is absent or empty. A read error cannot establish absence. Stop on conflicting versions of the latest charter.
- Inspect weekly to-do spreadsheets. Read tab metadata first. Parse day-month-year names and read only the Mondays in `sheet.weeks`. Key tabs by spreadsheet ID and gid. Group by date. Ignore header-only copies. Count identical data rows once. Mark differing copies unresolved. Never fill a gap from an earlier week.
- Read monthly Docs named “Mon daily log YYYY” in each relevant `Daily logs` folder. Accept the full month name. Read all matching months and dated tabs within `start` through `end`. Use tab dates or dated headings. Count matching copies once. Mark missing, empty and conflicting dates explicitly.
- Keep the selected IDs, dates, roles, coverage and gaps with the evidence. With direct reads use the tool results in memory. Never copy source bodies into commands or the conversation.

## Connector protocol for hosts with structured tool calls

Replace `--plan` with `--connector`. Use a pipe or a raw terminal with echo disabled. Read one JSON request per line. Call only these read operations. Return each structured result as one line of JSON on stdin. Send `{"isError":true}` on a failed read. Never invent a reply.

| Operation | Host call |
|---|---|
| `list_folder_page` | List one page by folder URL and page token |
| `get_document` | Read the Doc with its tab titles and bodies |
| `get_spreadsheet_metadata` | Read tab names, IDs and grid sizes |
| `get_spreadsheet_ranges` | Read the requested bounded ranges in order |

In Codex, use the available `mcp__codex_apps__google_drive_` tools with these suffixes and the supplied `args`. In Claude Code, discover the installed equivalents. If a tool uses a different shape, map its fields or use direct reads with the plan. Keep source contents out of tool logs.

Both `--connector` and `--gws` finish with a private manifest path. Read `daily.docs_json` and, for weekly runs, `charter.path` and `sheet.tabs_json`. Check `daily.missing_dates` and `sheet.missing_weeks`. Only use paths with valid data. Discard the run's private temporary directory after use, including on failure.
