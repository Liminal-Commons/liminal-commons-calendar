#!/usr/bin/env python3
"""HTTP-level e2e for liminalcalendar.com. No creds needed for public checks.
Exit 0 = all green, 1 = failure. Signed-in flows need a test login (see README).
Checks: homepage renders, /api/events 200 with events, auth session endpoint up,
/welcome (sign-in) renders, /guest guest-view reachable.
"""
import sys
import urllib.request

BASE = "https://liminalcalendar.com"
FAIL = []


def get(path, timeout=25):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "liminal-e2e/1.0"})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read()[:200000].decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 - report any transport failure
        return None, f"{type(e).__name__}: {e}"[:200]


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""))
    if not cond:
        FAIL.append(name)


s, b = get("/")
check("homepage-200", s == 200, f"HTTP {s}")
check("homepage-brand", "Liminal Calendar" in b)

s, b = get("/api/events")
check("api-events-200", s == 200, f"HTTP {s}")
import json as _json  # noqa: E402

try:
    ev = _json.loads(b) if s == 200 else []
    check("api-events-nonempty", isinstance(ev, list) and len(ev) > 0, f"{len(ev)} events")
except Exception as e:  # noqa: BLE001
    check("api-events-json", False, str(e)[:100])

s, _ = get("/api/auth/session")
check("api-auth-session-up", s == 200, f"HTTP {s}")

s, b = get("/welcome")
check("welcome-renders", s == 200 and "Sign in" in b, f"HTTP {s}")

s, b = get("/guest")
check("guest-reachable", s == 200, f"HTTP {s} {b[:80]}")

print(f"\n{len(FAIL)} failures" if FAIL else "\nALL GREEN")
sys.exit(1 if FAIL else 0)
