#!/usr/bin/env python3
"""One-off: Jev-rank the code-review findings. Prints top-3 with confidence."""
import json
import os
import urllib.request

F = [
    "no sender allowlist in bot.py: any Telegram user drives full-tool coding agent",
    "zombie procs: spawn_agent leaks Popen handle, monitor never reaps children",
    "monitor uses DEFAULT_AGENT timeout for all agents",
    "GITHUB_TOKEN embedded in git clone URL (process list + .git/config leak)",
    "naive event merge drops concurrent edits, crashes on list-shaped JSON",
    "import-time int(env) crashes bot on bad CHAT_TIMEOUT/HISTORY_LIMIT",
    "docker image lacks hermes/opencode CLIs so dispatch always fails; runs as root",
    "split_message/summarize_log risk Telegram 4096-char API errors",
    "@agent dispatch destroys quoting/newlines via split/join",
    "/cancel any-chat run ids, unverified kill, unreliable win32 terminate",
    "no test suite; make test needs live secrets",
    "new scripts untracked but documented; default repo string contradicts env/CI",
]
CRIT = {str(i): f for i, f in enumerate(F)}
body = {
    "model": "jev-latest",
    "state": {"project": "Single-user Telegram vibecoding gateway on a PC. "
              "Standalone bot.py is NOT the live bot (live is Hermes gateway).",
              "findings": F},
    "questions": {
        "fix_first": {
            "type": "choice",
            "instructions": "Which finding should be fixed first for repo health and owner safety?",
            "criteria": CRIT,
        },
        "fix_second": {
            "type": "choice",
            "instructions": "Excluding the top security item, which fix gives the most reliability per effort?",
            "criteria": CRIT,
        },
        "fix_third": {
            "type": "choice",
            "instructions": "Which low-effort hygiene item should ride along in the same session?",
            "criteria": CRIT,
        },
    },
}
req = urllib.request.Request(
    "https://api.typesafe.ai/v1/systemone",
    data=json.dumps(body).encode(),
    headers={"Authorization": "Bearer " + os.environ["TYPESAFE_API_KEY"],
             "Content-Type": "application/json"},
)
d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
for q, a in d["answers"].items():
    print(f"{q} => #{a['choice']} {F[int(a['choice'])][:75]} | conf {a['confidence']:.2f}")
