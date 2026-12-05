# MoonLab IELTS — Lighthouse Full-System Audit Suite

Reusable authenticated Lighthouse runner (Desktop + Mobile) covering all 42 Next.js App Router pages across Public, Student, Expert, and Admin roles.

## Setup

```bash
cd tools/lighthouse-audit
npm install
```

Update `dynamic-routes.json` whenever live production IDs change.

## Credentials via Environment Variables

Never hardcode credentials into tracked files. Pass them via shell environment variables before running:

```powershell
$env:LH_STUDENT_EMAIL="student@example.com"
$env:LH_STUDENT_PASSWORD="..."
$env:LH_EXPERT_EMAIL="expert@example.com"
$env:LH_EXPERT_PASSWORD="..."
$env:LH_ADMIN_EMAIL="admin@example.com"
$env:LH_ADMIN_PASSWORD="..."
```

## Usage

```bash
# Full 42-route audit (Desktop + Mobile)
node run-audit.mjs --base-url=https://moonlab.live --role=all --device=both

# Smoke test specific routes
node run-audit.mjs --only=/login,/learning-profile --device=desktop

# Single role
node run-audit.mjs --role=admin --device=both --out=results/admin-pass

# Rebuild summary markdown/json from an existing results directory
node summarize.mjs results/<run-id>
```

## Output

Each run creates `results/<run-id>/`:
- `raw/<role>__<route_slug>__<device>.json` — full Lighthouse LHR JSON
- `summary.json` — structured metrics, averages, CWV pass counts, and recurring audit issues
- `summary.md` — human-readable matrix & top failing audits table
