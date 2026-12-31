# PostHog Setup Guide — Analytics for the Chief of Staff

The hooks can record `weekly_coach_run`, `job_research_run`, `job_research_update` and `what_i_got_done`. Use a private project. The daily note event includes its full text. Review the payloads before enabling capture.

---

## 1. Create the project

1. Sign in to the PostHog account you want to use.
2. Create a new project (suggested name: `chief-of-staff`).
3. From **Project Settings → API Keys**, copy:
   - **Project API key** (`phc_…`) — write key for event capture.
4. From **Personal Settings → Personal API Keys**, create a key scoped to this project only. Copy:
   - **Personal API key** (`phx_…`) — read/write key for the MCP server.

---

## 2. Set env vars (via direnv)

Env vars live in a project-local `.env` file (gitignored) and load automatically when you `cd` into the project via [direnv](https://direnv.net/).

Install direnv once:

```bash
brew install direnv
# add this to ~/.zshrc (once):
eval "$(direnv hook zsh)"
```

Create `.env` in the project root:

```bash
export POSTHOG_API_KEY="phc_..."              # project write key, used by the hook
export POSTHOG_HOST="https://us.posthog.com"  # or https://eu.posthog.com
export POSTHOG_PERSONAL_API_KEY="phx_..."     # personal key, used by the MCP server
```

The repo already ships with an `.envrc` containing `dotenv`, which tells direnv to source `.env`. Authorize it once:

```bash
cd ~/ai-chief-of-staff
direnv allow .
```

Verify (after `cd`-ing into the project):

```bash
echo $POSTHOG_API_KEY | head -c 8        # → phc_
echo $POSTHOG_PERSONAL_API_KEY | head -c 8   # → phx_
```

**Alternative (no direnv):** Keep the same `.env` and manually `source .env && claude` every time you start a session.

---

## 3. Register the PostHog MCP server

The repository registers the job research hook on `PostToolUse` and `Stop`. Weekly coaching and daily notes use `Stop`. See [settings](../.claude/settings.json). The PostHog MCP server in `.mcp.json` uses the personal key for queries.

Restart Claude Code after editing so the MCP server picks up the env var.

---

## 4. Verify end-to-end

### MCP reachable

Start a new Claude Code session from the project root and run `/mcp`. You should see `posthog` listed.

In a Claude session, ask: "Use the PostHog MCP to get the current project details." It should return your new project (confirm the ID is **not** any production project).

### Test capture offline

From the repository root, run `python3 -m pytest .claude/hooks/tests` with pytest installed. Capture tests use synthetic inputs and mocked delivery. For a real run, check the expected event in your private project.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `/mcp` doesn't list `posthog` | MCP entry missing from `.mcp.json` (see step 3), or `POSTHOG_PERSONAL_API_KEY` unset in the shell that launched Claude Code |
| No events in PostHog, no errors in `hook-debug.log` | Check the workflow hook path in `.claude/settings.json` |
| `curl failed` in `hook-debug.log` | Wrong `POSTHOG_HOST` or invalid `phc_…` key |
| `403 / 401` response | Using personal key (`phx_…`) where project key (`phc_…`) is expected, or vice versa |
