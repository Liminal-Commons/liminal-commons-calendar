#!/usr/bin/env python3
"""Jev event moderation for the Liminal Commons calendar.

Reads one event as JSON (file path arg or stdin), asks Jev for a verdict,
prints approve/review/reject + confidence. Code owns thresholds; Jev judges.
Needs TYPESAFE_API_KEY in env (erik profile .env has it).

Usage: python3 moderate_event.py event.json  (or pipe JSON via stdin)
"""
import json
import os
import sys
import urllib.request

ENDPOINT = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-latest"
# Per TypeSafe confidence guidance: three tiers scaled to stakes. Showing an
# event is reversible (unpublish), hiding a legit one costs trust, so:
# - approve + high confidence -> SHOW
# - approve + medium confidence, or any review -> HUMAN
# - reject + high confidence -> HIDE (plus human notified); else HUMAN
# Runner-up rule (cookbook pattern): a losing option above 0.25 means genuine
# ambiguity -> HUMAN regardless of the winner.
AUTO_SHOW_CONFIDENCE = 0.85
HIDE_CONFIDENCE = 0.9
RUNNER_UP_CONFIDENCE = 0.25
UNCERTAIN_FLOOR = 0.5


def judge(event: dict, api_key: str) -> dict:
    body = {
        "model": MODEL,
        "state": {
            "title": event.get("title", ""),
            "description": str(event.get("description", ""))[:2000],
            "visibility": event.get("visibility", "public"),
            "creator_name": event.get("creator_name", ""),
            "starts_at": event.get("starts_at", ""),
        },
        "questions": {
            "approve_public": {
                "type": "choice",
                "instructions": (
                    "Decide whether this calendar event is fit for the public "
                    "Liminal Commons calendar."
                ),
                "criteria": {
                    "approve": "Genuine community event: real title, time, join info",
                    "review": "Unclear or suspicious: missing details, spam-like",
                    "reject": "Clearly spam, scam, or policy-violating",
                },
            }
        },
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main() -> int:
    api_key = os.environ.get("TYPESAFE_API_KEY", "")
    if not api_key:
        print("TYPESAFE_API_KEY not set", file=sys.stderr)
        return 2
    raw = open(sys.argv[1]).read() if len(sys.argv) > 1 else sys.stdin.read()
    event = json.loads(raw)
    ans = judge(event, api_key)["answers"]["approve_public"]
    verdict, conf = ans["choice"], ans["confidence"]
    probs = ans.get("probabilities", {})
    runner_up = max((p for o, p in probs.items() if o != verdict), default=0.0)
    if conf < UNCERTAIN_FLOOR or runner_up > RUNNER_UP_CONFIDENCE:
        action = "HUMAN"  # genuinely unsure or ambiguous -> never auto-act
    elif verdict == "approve" and conf >= AUTO_SHOW_CONFIDENCE:
        action = "SHOW"
    elif verdict == "reject" and conf >= HIDE_CONFIDENCE:
        action = "HIDE+NOTIFY"
    else:
        action = "HUMAN"
    print(f"verdict={verdict} confidence={conf:.2f} action={action}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
