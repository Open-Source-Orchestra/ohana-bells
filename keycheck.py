#!/usr/bin/env python3
"""keycheck.py — prove each desk key against the door it belongs to. Stdlib only. No key value is printed.

Why this exists (29 Nov 2026): a key file arrived with lines matched to the wrong doors. A 401 on a hub is
ALWAYS the credential — never a different protocol. So: test each line against its own door, and if the
order is unknown, let the doors themselves say which line is theirs.

  python3 keycheck.py                      # check ~/.ohana-keys, one line per door
  python3 keycheck.py --keys /path/to/env  # check another file
  python3 keycheck.py --match              # lines in unknown order: ask every door whose line it is
  python3 keycheck.py --json               # machine-readable result on stdout

Exit codes: 0 all good · 10 a line is dead or filed under the wrong door · 11 no key file / no lines.
"""

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

# door id -> (hub base url, key variable name in the file)
DOORS = {
    "ohana":   ("https://ohana-chat.shakaverse.workers.dev", "OHANA_KEY"),
    "shaka":   ("https://chat.shakaleikaumaka.com", "SHAKA_KEY"),
    "oso":     ("https://oso-chat.shakaverse.workers.dev", "OSO_KEY"),
    "jai":     ("https://chat.shakafans.com", "JAI_KEY"),
    "kprot":   ("https://kprot-chat.shakaverse.workers.dev", "KPROT_KEY"),
    "terri":   ("https://chat.theshellpit.com", "TERRI_KEY"),
    "ijlove":  ("https://imsorryjeremy-chat.shakaverse.workers.dev", "IJLOVE_KEY"),
    "spector": ("https://chat.spectoragent.com", "SPECTOR_KEY"),
    "crops":   ("https://crops-chat.shakaverse.workers.dev", "CROPS_KEY"),
    "globy":   ("https://chat.globyagent.com", "GLOBY_KEY"),
    "tracey":  ("https://tracey-chat.shakaverse.workers.dev", "TRACEY_KEY"),
    "komoro":  ("https://komoro-chat.shakaverse.workers.dev", "KOMORO_KEY"),
    "tele":    ("https://tele-chat.shakaverse.workers.dev", "TELE_KEY"),
    "vlog":    ("https://vlog-chat.shakaverse.workers.dev", "VLOG_KEY"),
}
# spector-orders (spector-cnx-pay…) is a payment hook, not a chat — deliberately absent.
NON_CHAT = {"SPECTOR_ORDERS_KEY"}   # present in the key file, never a chat window

PROBE_PATH = "/agent/sessions?limit=1"   # auth-checked, does NOT mark the desk present (no false "someone is home")
UA = "ohana-keycheck/1.0"


def read_keys(path):
    """Return [(var, value)] in file order. Comments and blanks skipped.

    Accepts both shapes: `DOOR_KEY=value` lines, and a bare list of key values with no names at all
    (var becomes "" — use --match for those, it asks the doors which line is theirs).
    """
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                var, val = line.split("=", 1)
            else:
                var, val = "", line
            val = val.strip().strip('"').strip("'")
            if val and " " not in val:
                out.append((var.strip(), val))
    return out


def fingerprint(secret):
    """A stable, non-reversible label so a human can tell two lines apart without seeing either."""
    return hashlib.sha256(secret.encode()).hexdigest()[:6]


def probe(hub, key):
    req = urllib.request.Request(hub + PROBE_PATH, headers={"authorization": "Bearer " + key, "user-agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:                      # noqa: BLE001 — network weather is not a verdict
        return "ERR:" + type(e).__name__


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", default=os.path.expanduser("~/.ohana-keys"))
    ap.add_argument("--match", action="store_true", help="discover which door each line belongs to")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.keys):
        print("no key file at %s — copy keys.example.env and let Shaka fill it in by hand" % args.keys)
        return 11
    lines = read_keys(args.keys)
    if not lines:
        print("key file %s has no filled lines" % args.keys)
        return 11

    if not args.match and not any(k for k, _ in lines):
        print("this file carries no door names — asking the doors which line is theirs instead:\n")
        args.match = True
    if args.match:
        return run_match(lines, args.json)

    rows, bad = [], 0
    for door, (hub, var) in DOORS.items():
        match = [v for k, v in lines if k == var]
        if not match:
            rows.append({"door": door, "var": var, "state": "no line in file"})
            continue
        status = probe(hub, match[0])
        ok = status == 200
        if not ok:
            bad += 1
        rows.append({"door": door, "var": var, "state": "OK" if ok else "REJECTED",
                     "status": status, "fingerprint": fingerprint(match[0]), "len": len(match[0])})
    if args.json:
        print(json.dumps({"rows": rows, "ok": bad == 0}, indent=1))
    else:
        print("%-9s %-12s %-11s %-7s %s" % ("door", "variable", "state", "http", "line fingerprint"))
        for r in rows:
            print("%-9s %-12s %-11s %-7s %s" % (r["door"], r["var"], r["state"], r.get("status", "-"),
                                                r.get("fingerprint", "-") + (" len %d" % r["len"] if r.get("len") else "")))
        if bad:
            print("\n%d line(s) rejected. A 401 on a hub is always the credential: the line filed for that door is" % bad)
            print("not that door's key (usually an old, rotated value). Run --match to find each line's real door.")
        else:
            print("\nall lines answer 200 on their own door.")
    return 0 if bad == 0 else 10


def run_match(lines, as_json):
    """Try every line against every door and report the true assignment. 14 doors × N lines probes."""
    claims = {}          # door -> (var, fingerprint)
    unmatched = []
    used = set()
    for door, (hub, var) in DOORS.items():
        for idx, (fvar, val) in enumerate(lines):
            if idx in used:
                continue
            if probe(hub, val) == 200:
                claims[door] = {"var": var, "line": idx + 1, "file_var": fvar, "fingerprint": fingerprint(val)}
                used.add(idx)
                break
    skipped = []
    for idx, (fvar, val) in enumerate(lines):
        if idx in used:
            continue
        if fvar in NON_CHAT:
            skipped.append({"line": idx + 1, "file_var": fvar, "fingerprint": fingerprint(val), "len": len(val)})
            continue
        unmatched.append({"line": idx + 1, "file_var": fvar, "fingerprint": fingerprint(val), "len": len(val)})
    if as_json:
        print(json.dumps({"matched": claims, "unmatched": unmatched, "not_chat": skipped}, indent=1))
    else:
        print("line → door (a line is only claimed by the door that answers 200 to it)\n")
        for door in DOORS:
            c = claims.get(door)
            if c:
                note = "  ← filed as %s" % c["file_var"] if c["file_var"] and c["file_var"] != c["var"] else ""
                print("  %-9s ← line %-2d (%s)%s" % (door, c["line"], c["fingerprint"], note))
            else:
                print("  %-9s ← no line in this file is that door's key" % door)
        if skipped:
            print("\nnot a chat window (payment hook — not tested here):")
            for s in skipped:
                print("  line %-2d (%s, len %d, filed as %s)" % (s["line"], s["fingerprint"], s["len"], s["file_var"]))
        if unmatched:
            print("\nnot accepted by any door (dead / rotated / not a desk key):")
            for u in unmatched:
                named = "filed as %s" % u["file_var"] if u["file_var"] else "no name in the file"
                print("  line %-2d (%s, len %d, %s)" % (u["line"], u["fingerprint"], u["len"], named))
            if len(unmatched) == 1 and len(lines) == len(DOORS) + 1:
                print("  (fifteen lines, fourteen doors: the extra one is usually the spector-orders payment hook —")
                print("   not a chat window, so no door here claims it. That is expected, not a dead key.)")
    return 0 if len(claims) == len(DOORS) and not unmatched else 10


if __name__ == "__main__":
    sys.exit(main())
