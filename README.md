# wayangge

Autonomous security testing engine. Default: attacking, rather than merely scanning.

## Use
    wayangge                 # ask for target; empty = chat mode
    wayangge --fast --no-probe
    wayangge --profile <name> --target <url> --print "<job>"
    wayangge --list-profiles

Mode: `hack` (default for target), `chat`. `WY_MODE` dihormati.

## Profil model
`~/.wayangge/profiles/<name>.env` — `DARKCODE_BASE_URL`, `DARKCODE_MODEL`,
`ANTHROPIC_API_KEY`, `DARKCODE_MAX_TURNS`. Probe ber-cache 10 menit.

## Work cycle
`wy xp <technique> <url>` → `verify.sh <type> <url> <param> <payload>` → `claim`
Verify type: git_exposure env_exposure backup_file dir_listing sqli_time
sqli_error xss lfi ssrf open_redirect cors default_creds crlf hostheader

## A session by oneself
`bash scripts/sess.sh <url>` — attempt to register/log in; cookies will be saved to
`~/.wayangge/run/<host>/cookies.txt`. The shim automatically utilizes that cookie file.

## ML
`darkcode/ml/` — contextual bandits. Outcomes are recorded per step, `lessons` are injected into the prompt, and rankings are used for `next_tools`. Automatic rotation occurs at 20 MB.

## Report
Structure: Verified / Suspected / Negative / In-progress. Written once at the end,
exported to `/mnt/g/wayangge/<host>/`.

## Map
net/ recon/ verify/ data/ kb/ ui/ ops/ state/ profiles/ run/

## Ethics and Legal

This tool is intended solely for:
- Assets you own
- Official labs/CTFs (DVWA, TryHackMe, HackTheBox, Root-Me Challenges, Pentest-Ground)
- Engagements with written authorization (bug bounties, contracted penetration tests)

**FORBIDDEN** ...used against a target audience without written permission.
The user bears full responsibility for legal compliance (the ITE Law, the CFAA, and cyber laws in their respective jurisdictions).
Tidak ada garansi. Lihat LICENSE.

## Configuration

Copy `darkcode/scope.yaml.example` to `darkcode/scope.yaml` and adjust it
according to your lab/authorized target.

Default export location for evidence: `/tmp/wy/lab/loot/` (can be overridden via `WY_EXPORT`).

## Eval holdout

Run with an empty bandit DB so that the ranking is not influenced by the outcomes of previous sessions:

    WY_BANDIT_DB=/tmp/holdout-empty.db python3 -m darkcode.ml.enhance.eval_holdout 5

With an empty DB, hit@5 = 75% (3/4). With a production `bandit.db` that already contains
outcomes from other sessions, the hit@5 may decrease because the ranking reflects historical outcomes.
