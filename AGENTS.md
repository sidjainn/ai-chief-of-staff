# Chief of Staff — Project Instructions

This project is a personal AI Chief of Staff built on Claude Code.
It uses skills and hooks together as a system — not one feature at a time. Every workflow lives as a skill so it ports cleanly to other harnesses (Codex etc.).

## How this system works

```
/weekly-coach                    # Weekly reflection + next-week planning
  └── reads the latest charter, weekly plans and journals across Reflections year folders through the host’s Google connector
  └── reads latest private Garmin data for a dated running summary in the weekly reflection
  └── 6-week patterns + WHY-it-sticks   # interference + immunity-to-change diagnosis
  └── scores last week's coaching moves # intervention ledger — learns what moves sid
  └── state-scaled major items   # depleted week → fewer/smaller items (read journal energy first)
  └── writes weeks/<ISO>/        # reflection.md (single doc — patterns + 2-4 major items folded in)
  └── reads maps/strengths.md      # majors must point his edge at something worth it
  └── updates immunity-map + intervention-ledger (§1 rewritten, §2 rolled) + weekly-coach-log
  └── hook captures counts + state + intervention-hit-rate + interference to PostHog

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

/email-triage                    # Morning triage (email + calendar)
  └── reads context/             # Priorities, team, comms style
  └── triggers hook              # Logs triage to email-runs/<DATE>.md

"draft a reply"                  # After triage flags an email
  └── activates email-reply skill
  └── reads communication-style.md + my-team.md

/shopping-assist <product>       # Pre-purchase advisor
  └── reads shopping-context/    # profile, inventory, interests, budget, sources
  └── reads Flipkart + Swiggy xlsx + Gmail (recent orders)
  └── 3-candidate shortlist w/ 5-dim scoring + cross-platform price parity
  └── card-discount math (Flipkart Axis / SBI Rupay / Swiggy HDFC)
  └── writes .shopping/reccos/<slug>/{brief,shortlist,price-parity,verdict}.md
  └── appends shopping-advise-log; hook captures to PostHog

/reccos [topic]                  # Proactive discovery
  └── same shopping-context/
  └── 3-5 tagged items ([upgrade]/[gap]/[interest-match]/[swap-from-current])
  └── always includes mfr + retailer + 1 social link
  └── deep-dive via /shopping-assist <slug>
  └── appends shopping-reccos-log; hook captures to PostHog
```

## Key files

| File | Purpose |
|------|---------|
| `.claude/skills/email-triage/context/my-priorities.md` | What matters this quarter (gitignored, real personal content) |
| `.claude/skills/email-triage/context/my-team.md` | Who people are and how to handle them (gitignored) |
| `.claude/skills/email-triage/context/communication-style.md` | How I write — voice and rules (gitignored) |
| `.claude/skills/email-triage/example.context/` | Public template — sample dummy context committed for repo readers; never read at runtime |
| `.claude/skills/weekly-coach/SKILL.md` | Weekly reflection + planning skill — slash `/weekly-coach` |
| `.claude/skills/garmin-monthly-coach/SKILL.md` | Garmin incremental refresh, monthly review, and weekly-report method |
| `garmin/` | Private Garmin database and coaching profile, symlinked from `ai-chief-of-staff-private`; ignored by Git in this public repo |
| `.claude/skills/what-did-i-get-done-today/SKILL.md` | Nightly "what did i get done" note — slash `/what-did-i-get-done-today`; scheduled 10pm IST |
| `.claude/skills/what-did-i-get-done-today/context/sources.md` | WhatsApp ids + voice guide id (gitignored, symlinked to private repo) |
| `what-i-got-done/<YYYY>/<DATE>.md` | Daily notes (gitignored, symlinked to private repo) |
| `.claude/skills/job-research/SKILL.md` | Heavy first-pass research on a new company — slash `/job-research`; auto-triggers on JDs / job URLs / "interviewing at X" |
| `.claude/skills/update-job/SKILL.md` | Light post-meeting update on an already-tracked company — slash `/update-job`; auto-triggers on meeting recaps / "had a call with X" / pasted notes mentioning a tracked co |
| `.claude/skills/email-triage/SKILL.md` | Morning email + calendar triage — slash `/email-triage` |
| `.claude/skills/email-reply/SKILL.md` | Email drafting skill — auto-triggers on "draft a reply" |
| `jobs/me/resume.md` | Sid's resume — read every job-research invocation |
| `jobs/me/interests.md` | What sid wants in a role — used to score fit |
| `.claude/hooks/_hook_common.py` | Shared library — transcript resolution, .env loading, JSONL parse, idempotency, PostHog capture, pre-gate cache |
| `.claude/hooks/post_triage_log.py` | Auto-log hook (writes to `email-runs/<DATE>.md`) |
| `email-runs/<DATE>.md` | Per-day triage runs (gitignored) — one file per day, one section per run |
| `.claude/hooks/posthog_capture.py` | PostHog event hook for email-triage |
| `logs/posthog-email-triage-sent.log` | Idempotency ledger — sent triage events (gitignored) |
| `.claude/skills/weekly-coach/charter-pillar-modes.md` | Pillar-mode tags (cadence/episodic/hybrid) — coach lens for charter coverage |
| `.claude/hooks/posthog_weekly_coach_capture.py` | PostHog event hook for weekly-coach |
| `.claude/hooks/posthog_job_research_capture.py` | PostHog event hook for job-research |
| `.claude/hooks/posthog_what_i_got_done_capture.py` | PostHog event hook for what-did-i-get-done-today — Stop hook, also called directly by the skill |
| `logs/posthog-what-i-got-done-sent.log` | Idempotency ledger — one line per note date + body hash (gitignored) |
| `weeks/<ISO>/` | Per-week reflection.md — single doc (gitignored) |
| `maps/weekly-coach-log.md` | Machine-readable summary log, one block per run — PostHog hook scans this (gitignored, symlinked to private repo) |
| `maps/immunity-map.md` | Root-cause (competing commitment + big assumption) per chronic-stuck item; corrections added as dated lines (gitignored, symlinked to private repo) |
| `maps/intervention-ledger.md` | Every coach push tagged by type + outcome — learns what moves sid. §1 standing register (rewritten each run: what lands, what doesn't, retired reads) + §2 rolling table, last 6 weeks (gitignored, symlinked to private repo) |
| `maps/strengths.md` | Demonstrated strengths from 6mo of evidence — the engine (generate alone / unstick via contact), the unlock mechanism for 3+ week stuck items, retracted coach reads (gitignored, symlinked to private repo) |
| `maps/intervention-archive.md` | Frozen verbatim ledger trail for weeks aged out of §2 — never rewritten (gitignored, symlinked to private repo) |
| `.claude/skills/shopping-assist/SKILL.md` | Pre-purchase advisor — slash `/shopping-assist <product>` |
| `.claude/skills/shopping-reccos/SKILL.md` | Proactive discovery — slash `/reccos [topic]` |
| `.claude/skills/shopping-context/*.md` | Shared shopping context (gitignored): profile, inventory, interests, budget-rules, data-sources |
| `.shopping/reccos/<slug>/` | Per-advise output: brief + shortlist + price-parity + verdict (gitignored) |
| `.claude/hooks/posthog_shopping_capture.py` | PostHog event hook for shopping-assist + shopping-reccos |
| `logs/shopping-advise-log.md` | Per-/shopping-assist log blocks (gitignored) |
| `logs/shopping-reccos-log.md` | Per-/reccos log blocks (gitignored) |
| `logs/posthog-shopping-sent.log` | Idempotency ledger for shopping PostHog events (gitignored) |

## Updating your context

These files are the system's brain. Keep them current:
- Update `my-priorities.md` each quarter
- Update `my-team.md` when org changes
- Update `communication-style.md` if you correct the output repeatedly

## Rules for Claude in this project

- Always read context files before triaging or drafting
- Never open with "I hope this email finds you well" or any banned phrase from communication-style.md
- Hartwell Group emails always CC Marcus Webb and Sarah Chen
- When in doubt about priority, refer to my-priorities.md
- The weekly log is auto-generated — do not edit it manually
