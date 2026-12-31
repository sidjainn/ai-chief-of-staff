# Personal Assistant

> Built on Claude Code. Skills + hooks wired into one system that gets smarter the more context you give it.

Top-level: a personal assistant that lives in this repo. Underneath: discrete **use cases**, each a self-contained workflow w/ its own skills and artifacts. Add new ones without disturbing the others.

Every workflow is a skill — so the same setup ports cleanly to Codex or any other harness with skill auto-discovery.

---

## Use cases


| Use case                       | Trigger                                                                                                  | What it does                                                                                                                                                                                                                                                                                                                                                                                |
| ------------------------------ | -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Growth Buddy**               | `/weekly-coach`                                                                                          | Monday reflection + planning coach. Reads the latest charter, weekly plans and monthly journals across years from Reflections. Discusses the week, helps you refine your priorities and updates one private `weeks/<ISO-week>/reflection.md` plus coach memory in `maps/`. The Stop hook captures `weekly_coach_run`. |
| **Garmin Monthly Coach** | `/garmin-monthly-coach` | Reviews training using the Garmin connector and the private database. |
| **Day Closer**                 | `/what-did-i-get-done-today` · scheduled 10pm                                                             | Nightly "what did i get done today?" note for accountability + closure. Reads the day's delta from Instinct (WhatsApp to-do agent) + own WhatsApp messages, Gmail, Calendar, Granola, and Claude Code / Codex sessions + git commits. Writes a short note in sid's voice — done / let go / tomorrow. Pushed straight to the private repo under `what-i-got-done/`. Hook posts `what_i_got_done` to PostHog w/ the full note body + section counts. |
| **Job Researcher**             | `/job-research <jd-or-link>` · `/update-job <slug>` · pasted JD / "interviewing at X" / "had a call w/ " | Deep research per company w/ parallel subagents (company / role / comp / interviewers / Granola). Verification pass cross-checks numbers. Synthesizes candidate-personalized doc under `jobs/<slug>/`. Re-runs append dated updates — running doc as memory. Light update path pulls fresh Granola (w/ deeplink) + folds in notes, no re-research.                                          |

---

## How a use case is built

Edit shared skills in `.agents/skills/`. Each matching folder in `.claude/skills/` links to that copy for Claude Code. Keep private skills separate.

Every use case follows the same pattern:

```
.claude/skills/    # workflows — slash-invokable (/skill-name) and auto-triggered 
                   # each skill keeps its own context: example.context/ (public template) + context/ (gitignored real content)
.claude/hooks/     # silent persistence — logs, telemetry
artifacts/         # running docs (logs/, jobs/<slug>/, ...) — memory, not snapshots
```

- **Skills** = the workflow. Type `/<skill-name>` to invoke, or trigger via natural-language phrases ("interviewing at X", "had a call w/ ").
- **Hooks** = invisible. Run after tool calls, persist state. Useful for transmitting events to posthog.
- **Artifacts** = append-only. Re-runs add dated sections, never overwrite.

---

## Repo structure

```
ai-chief-of-staff/
├── AGENTS.md                           # Project rules — read by every harness (Codex, Claude Code, ...)
├── .claude/
│   ├── CLAUDE.md                       # Symlink → ../AGENTS.md so Claude Code loads the same rules
│   ├── settings.json                   # MCP servers + hooks
│   ├── skills/
│   │   ├── weekly-coach/SKILL.md       # growth-buddy (reflection + planning)  — /weekly-coach
│   │   ├── garmin-monthly-coach/       # Garmin incremental sync + monthly review skill
│   │   ├── what-did-i-get-done-today/  # day-closer (nightly note)              — /what-did-i-get-done-today
│   │   │   ├── SKILL.md
│   │   │   ├── scripts/harness_activity.py  # Claude Code + Codex prompts and git commits for a window
│   │   │   ├── example.context/        # Public template — WhatsApp ids, voice guide id
│   │   │   └── context/                # Real ids (gitignored)
│   │   ├── job-research/SKILL.md       # job-researcher (heavy first-pass)      — /job-research
│   │   └── update-job/SKILL.md         # post-meeting light update              — /update-job
│   ├── scripts/
│   │   └── fetch-coach-sources.sh      # Plans and checks reads from Reflections
│   └── hooks/
│       ├── posthog_job_research_capture.py  # Job-research telemetry → PostHog
│       ├── posthog_weekly_coach_capture.py  # Weekly-coach telemetry → PostHog
│       └── posthog_what_i_got_done_capture.py  # Daily note body + counts → PostHog
├── jobs/                               # job-researcher artifacts
│   ├── me/
│   │   ├── resume.md                   # Candidate lens
│   │   └── interests.md                # Yes/no signals
│   └── <company-slug>/                 # Auto-created per company
│       ├── README.md                   # TL;DR + fit + questions
│       ├── company.md, jd.md, comp.md
│       ├── interviewers/<name>.md
│       └── meetings/<date>-<slug>.md   # Granola summary w/ deeplink
├── what-i-got-done/<YYYY>/<DATE>.md    # day-closer notes (gitignored, symlinked to private)
├── weeks/<ISO-week>/                   # growth-buddy artifacts (gitignored)
│   └── reflection.md                   # single doc — patterns + next-week major items folded in
├── garmin/                             # private symlink to ai-chief-of-staff-private/garmin; never commit Garmin data
├── maps/                               # growth-buddy memory (gitignored, symlinked to private): immunity-map · intervention-ledger · weekly-coach-log
├── logs/                               # hook idempotency ledgers + per-run log blocks (gitignored)
└── setup/                              # MCP + PostHog setup guides
```

---

## Use case 1 — Growth Buddy

```
/weekly-coach
```

Share your own reflection first or skip straight to the coach's read. Discuss the past week and correct anything it missed. Then you name next week's priorities. The coach helps you weigh trade-offs and decide what to carry forward.

Weekly coaching and daily notes use the running AI's signed-in Google connector. They share [one source guide](.claude/scripts/coach-sources.md). The latest annual charter may be in the previous year's folder. The coach checks six and twelve weeks by date. It reports missing weeks and journal days.

The local helper uses Python 3.9+ for date calculations. This command prints the private root ID and dates without contacting Google.

```bash
bash .claude/scripts/fetch-coach-sources.sh --plan --as-of 2027-01-04
```

Use `--daily START END` for an inclusive range of journal dates. Hosts can read the planned sources directly or pass connector replies to `--connector`. Only use `--gws` when the connector is absent and the Google Workspace CLI already has read access. Connector runs need no CLI sign-in. Keep sharing unchanged.

**Private outputs** (gitignored)

- `weeks/<ISO-week>/reflection.md` — one dated review with carry-forward, state, wins, unresolved items, patterns, charter coverage and priorities. The coach saves the record after you decide.
- `maps/immunity-map.md` — competing explanations, optional tests and dated corrections. Repetition alone doesn't establish avoidance.
- `maps/intervention-ledger.md` — outcomes of distinct coaching suggestions, with unknowns left unscored. Preserve corrections and archive older rows.

The coach can challenge your interpretation when the evidence warrants it. You can disagree, revise the plan, or decide to make no new commitments. Corrections stay with the same week's record.

**Hook:** Stop-hook fires after the run, posts `weekly_coach_run` event to PostHog w/ item counts + state (depleted/steady/charged) + intervention-hit-rate + top interference type. The hit rate measures uptake of the coach's suggestions.

---

## Garmin Monthly Coach

Run `/garmin-monthly-coach` in Claude Code or `$garmin-monthly-coach` in Codex from this project. Use a host with the Garmin connector and access to the private `garmin/` directory. The review compares consecutive 28-day periods and the longer baseline. It saves one dated report under `garmin/reports/`, updates the review log, latest link and changelog, and skips an already completed date. Ask for a sync only to refresh data without making a report.

---

## Use case 2 — Job Researcher

```
/job-research https://jobs.lever.co/<co>/<id>
```

Auto-triggers on JDs, job URLs, "interviewing at X", or pasted recruiter mail.

**Full-research workflow:**

1. Reads `jobs/me/resume.md` + `jobs/me/interests.md` — candidate lens.
2. Dispatches parallel subagents: `company-researcher`, `role-analyzer`, `comp-triangulator`, `interviewer-profiler`, `granola-puller`. Each writes one file. Main agent never loads raw web fetches.
3. Verification pass — cross-checks funding / headcount / comp / valuation across artifacts. Catches subagent hallucinations before synthesis.
4. Synthesizes `jobs/<slug>/README.md` — TL;DR, fit score vs `interests.md`, comp band, interviewer notes, questions grouped by intent (preparation / de-risk / real problems).

**Light update workflow:**

```
/update-job company_ref
```

Or natural: "had a call w/ Posthog", "Posthog debrief". Pulls fresh Granola (w/ deeplink), folds in pasted notes, appends `## Update — DATE` block. No re-research. Doc accumulates.

**Hard rules:**

- Auth-walled sources (LinkedIn, Levels.fyi) escalate to sandboxed Playwright profile at `~/.claude-playwright-profile`.
- Every external reference embeds inline URL — no bare titles.
- Every URL validated before write — no dead links propagated across artifacts.
- Source-staleness tiers labeled: `priority` (last 6mo) / `context` (6mo–2yr) / `background` (>2yr).
- Re-runs append, never overwrite. Running doc = memory.

---

## Quick start

### 1. Clone

```bash
git clone https://github.com/sidjainn/ai-chief-of-staff.git
cd ai-chief-of-staff
claude
```

### 2. Personalize context

For job-researcher: seed `jobs/me/resume.md` + `jobs/me/interests.md` (skill auto-fetches from your site if missing).

For Growth Buddy and daily notes, copy `.env.example` to `.env` and set `WEEKLY_COACH_REFLECTIONS_ROOT_ID` to the Reflections folder ID. Keep it private.

### 3. Set up MCPs (optional)

- Gmail + Calendar: `[setup/mcp-setup.md](setup/mcp-setup.md)` (~2 min)
- PostHog telemetry: `[setup/posthog-setup.md](setup/posthog-setup.md)`
- Granola (job-researcher meeting pull): MCP entry already in `.mcp.json` — sign in once.
- Playwright profile (auth-walled research): `~/.claude-playwright-profile` — sid logs into LinkedIn / Levels.fyi once, sessions persist.
- Growth Buddy uses the host’s Drive, Docs and Sheets connector.

### 4. Run

```
/weekly-coach                            # growth-buddy (Monday morning)
/garmin-monthly-coach                    # monthly training review
/job-research <jd-or-link>               # job-researcher
/update-job <slug>                       # post-meeting light update
/what-did-i-get-done-today               # daily note
```

---

## Updating the system

- **Daily:** `/what-did-i-get-done-today` for a daily note.
- **Post-meeting:** `/update-job <slug>` or "had a call w/ " — running doc accumulates.
- **Weekly (Mon):** `/weekly-coach` — reflection doc gets richer w/ every week of data.
- **Monthly:** `/garmin-monthly-coach` for a training review.
- **Quarterly:** revisit the annual charter.
- **Output off?** Correct Claude once, then update the relevant context file. Never correct twice.

---

## Resources

- MCP setup: `[setup/mcp-setup.md](setup/mcp-setup.md)`
- PostHog setup: `[setup/posthog-setup.md](setup/posthog-setup.md)`

---

Built by [siddharth](https://www.linkedin.com/in/siddharth-j/) with inspiration from [@akshat2430](https://github.com/Akshat2430) · [other projects](https://sidjainn.github.io)
