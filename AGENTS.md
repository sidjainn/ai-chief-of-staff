# Chief of Staff — Project Instructions

This project is a personal AI Chief of Staff built on Claude Code.
It uses skills and hooks together as a system — not one feature at a time. Every workflow lives as a skill so it ports cleanly to other harnesses (Codex etc.).

## How this system works

```
/weekly-coach                    # Weekly reflection + next-week planning
  └── reads the latest charter, weekly plans and journals across Reflections year folders through the host’s Google connector
  └── compares six weeks of patterns and twelve weeks of episodic evidence
  └── reviews prior interventions, preserving uncertainty and corrections
  └── invites an optional first reflection, then discusses the evidence before planning
  └── the user names priorities first, the coach challenges and refines them
  └── saves weeks/<ISO-week>/reflection.md once decisions are clear and reconciles corrections in place
  └── reads maps/strengths.md for capabilities and counterexamples
  └── updates immunity-map + intervention-ledger (§1 rewritten, §2 rolled) + weekly-coach-log
  └── hook captures counts + state + intervention-hit-rate + interference to PostHog

/garmin-monthly-coach            # Standalone monthly training review or sync only
  └── reads the Garmin connector and private garmin/ database and profile
  └── saves dated reviews only in the private Garmin directory

/what-did-i-get-done-today       # Nightly 10pm note — accountability + closure for the day
  └── reads Instinct + own WhatsApp msgs, Drive journals, Gmail, Calendar, Granola, Claude Code + Codex sessions
  └── writes what-i-got-done/<YYYY>/<DATE>.md, commit + push in private repo
  └── hook sends what_i_got_done to PostHog w/ the full note body + section counts

/job-research <jd-or-link>       # Deep research on a job + company
  └── reads jobs/me/             # Resume + interests as candidate lens
  └── creates jobs/<slug>/       # Per-company running doc + research
  └── dispatches subagents       # Company / role / comp / interviewers / Granola

/update-job <slug-or-notes>      # Light post-meeting update on existing co
  └── pulls fresh Granola         # New meetings since last update
  └── folds in pasted notes       # Ad-hoc info from sid
  └── appends ## Update — DATE   # Dated section, doesn't overwrite

"had a call w/ <co>"             # Auto-triggers job-research skill
  └── routes to update workflow  # If <co> already in jobs/
```

## Key files

| File | Purpose |
|------|---------|
| `.claude/skills/weekly-coach/SKILL.md` | Weekly reflection + planning skill — slash `/weekly-coach` |
| `.claude/skills/garmin-monthly-coach/SKILL.md` | Standalone Garmin sync and monthly review |
| `garmin/` | Private Garmin database and coaching profile, symlinked from `ai-chief-of-staff-private`; ignored by Git in this public repo |
| `.claude/skills/what-did-i-get-done-today/SKILL.md` | Nightly "what did i get done" note — slash `/what-did-i-get-done-today`; scheduled 10pm IST |
| `.claude/skills/what-did-i-get-done-today/context/sources.md` | WhatsApp ids + voice guide id (gitignored, symlinked to private repo) |
| `what-i-got-done/<YYYY>/<DATE>.md` | Daily notes (gitignored, symlinked to private repo) |
| `.claude/skills/job-research/SKILL.md` | Heavy first-pass research on a new company — slash `/job-research`; auto-triggers on JDs / job URLs / "interviewing at X" |
| `.claude/skills/update-job/SKILL.md` | Light post-meeting update on an already-tracked company — slash `/update-job`; auto-triggers on meeting recaps / "had a call with X" / pasted notes mentioning a tracked co |
| `jobs/me/resume.md` | Sid's resume — read every job-research invocation |
| `jobs/me/interests.md` | What sid wants in a role — used to score fit |
| `.claude/hooks/_hook_common.py` | Shared library — transcript resolution, .env loading, JSONL parse, idempotency, PostHog capture, pre-gate cache |
| `.claude/skills/weekly-coach/charter-pillar-modes.md` | Pillar-mode tags (cadence/episodic/hybrid) — coach lens for charter coverage |
| `.claude/hooks/posthog_weekly_coach_capture.py` | PostHog event hook for weekly-coach |
| `.claude/hooks/posthog_job_research_capture.py` | PostHog event hook for job-research |
| `.claude/hooks/posthog_what_i_got_done_capture.py` | PostHog event hook for what-did-i-get-done-today — Stop hook, also called directly by the skill |
| `logs/posthog-what-i-got-done-sent.log` | Idempotency ledger — one line per note date + body hash (gitignored) |
| `weeks/<ISO>/` | Per-week reflection.md — single doc (gitignored) |
| `maps/weekly-coach-log.md` | Machine-readable summary log, one block per plan week — PostHog hook scans this (gitignored, symlinked to private repo) |
| `maps/immunity-map.md` | Tentative explanations, tests and dated corrections for persistent difficulties (gitignored, symlinked to private repo) |
| `maps/intervention-ledger.md` | Coach interventions by type and verified outcome. §1 standing register (rewritten each run: what lands, what doesn't, retired reads) + §2 rolling table, last 6 weeks (gitignored, symlinked to private repo) |
| `maps/strengths.md` | Demonstrated strengths, conditions, limits and retracted reads (gitignored, symlinked to private repo) |
| `maps/intervention-archive.md` | Frozen verbatim ledger trail for weeks aged out of §2 — never rewritten (gitignored, symlinked to private repo) |

## Rules for Claude in this project

- The weekly log is auto-generated — do not edit it manually
