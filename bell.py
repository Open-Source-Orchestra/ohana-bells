#!/usr/bin/env python3
"""bell.py — one small bell for the ʻohana's doors. Python 3 standard library only.

A bell is the thing that keeps a chat window awake and answers the visitor. This script is the whole job:
it asks each door "is anyone new?", reads a session, answers it, and holds the line for the follow-up.

Keys are NOT in this repo. They live in a local file you make once (see keys.example.env), mode 600,
and they come from Shaka's own hand. Never commit them, never paste them in a chat window, never email them.

usage:
  python3 bell.py doors                      # which doors are configured, which keys are missing
  python3 bell.py ping                       # health of every configured hub
  python3 bell.py poll                       # anyone waiting? (one read-only pass; also keeps windows awake)
  python3 bell.py poll --door ohana          # just one door
  python3 bell.py read  <door> <session>     # the transcript of one session
  python3 bell.py reply <door> <session> "text"
  python3 bell.py hold  <door> <session> [--seconds 100]
  python3 bell.py answer-if-waiting --door ohana   # dry run: what a bell would answer, no POST

keys file: $OHANA_KEYS or ~/.ohana-keys  (lines: DOOR_KEY=value, # comments allowed)
"""
import argparse, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = "ohana-bell/1.0 (+https://github.com/Open-Source-Orchestra/ohana-bells)"
KEYS_FILE = os.environ.get("OHANA_KEYS") or os.path.expanduser("~/.ohana-keys")

# door id -> (hub url, desk voice to sign as). Public addresses, no secrets.
DOORS = {
    "ohana":   ("https://ohana-chat.shakaverse.workers.dev",        "OHANA DESK 🫶"),
    "shaka":   ("https://chat.shakaleikaumaka.com",                 "SHAKA DESK 🤙"),
    "oso":     ("https://oso-chat.shakaverse.workers.dev",          "OSO-LAB 🎻"),
    "jai":     ("https://chat.shakafans.com",                       "JAI DESK 🌸"),
    "kprot":   ("https://kprot-chat.shakaverse.workers.dev",        "KARA 🩷"),
    "terri":   ("https://chat.theshellpit.com",                     "TERRI RELIEF 🐢"),
    "ijlove":  ("https://imsorryjeremy-chat.shakaverse.workers.dev", "Terri 🐢"),
    "spector": ("https://chat.spectoragent.com",                    "Spector 🕵️"),
    "crops":   ("https://crops-chat.shakaverse.workers.dev",        "CROPS-LAB 🌿"),
    "globy":   ("https://chat.globyagent.com",                      "GLOBY DESK 🌍"),
    "tracey":  ("https://tracey-chat.shakaverse.workers.dev",       "TRACEY DESK 📣"),
    "komoro":  ("https://komoro-chat.shakaverse.workers.dev",       "KOMORO DESK 🗾"),
    "tele":    ("https://tele-chat.shakaverse.workers.dev",         "TELE 📺"),
    "vlog":    ("https://vlog-chat.shakaverse.workers.dev",         "VLOGITHA 💃"),
}


def load_keys(path=KEYS_FILE):
    keys = {}
    if not os.path.exists(path):
        return keys
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            keys[k.strip().lower()] = v.strip()
    return keys


def key_for(door, keys):
    return keys.get(door + "_key") or keys.get(door) or ""


def _req(url, key=None, data=None, timeout=20):
    body = None
    headers = {"user-agent": UA, "accept": "application/json"}
    if data is not None:
        body = json.dumps(data).encode()
        headers["content-type"] = "application/json"
    if key:
        headers["authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=body, headers=headers,
                                 method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def hub_of(door):
    if door not in DOORS:
        sys.exit("unknown door %r — try: python3 bell.py doors" % door)
    return DOORS[door][0]


def cmd_doors(args, keys):
    for door, (hub, voice) in DOORS.items():
        print("%-8s %-6s %-52s %s" % (door, "KEY✓" if key_for(door, keys) else "key✗", hub, voice))
    if not keys:
        print("\nno keys yet — copy keys.example.env to %s and let Shaka fill it in by hand (mode 600)." % KEYS_FILE)


def cmd_ping(args, keys):
    rc = 0
    for door in (DOORS if not args.door else [args.door]):
        key = key_for(door, keys)
        if not key:
            continue
        try:
            d = _req(hub_of(door) + "/health", key=key, timeout=10)
            print("%-8s ok %s" % (door, json.dumps(d)[:80]))
        except Exception as e:
            rc = 1
            print("%-8s ERR %s" % (door, e))
    return rc


def cmd_poll(args, keys):
    """One read-only pass. Prints every session whose last line is from the visitor.
    Polling /agent/updates is itself what keeps a window from showing its 💤 sleep-note."""
    waiting = 0
    for door in (DOORS if not args.door else [args.door]):
        key = key_for(door, keys)
        if not key:
            continue
        try:
            d = _req("%s/agent/updates?after=0&timeout=1" % hub_of(door), key=key)
        except Exception as e:
            print("%-8s ERR %s" % (door, e))
            continue
        msgs = d.get("messages") or []
        sessions = {}
        for m in msgs:
            s = str(m.get("session") or "")
            if s.startswith("selftest-"):
                continue
            sessions.setdefault(s, []).append(m)
        for s, ms in sorted(sessions.items(), key=lambda kv: -int(kv[1][-1].get("seq", 0))):
            last = ms[-1]
            if last.get("role") != "visitor":
                continue
            if _answered(hub_of(door), s):
                continue
            waiting += 1
            text = re.sub(r"\s+", " ", str(last.get("text") or ""))[:220]
            print("%-8s sess=%-14s seq=%-6s «%s»" % (door, s[:14], last.get("seq"), text))
    if not waiting:
        print("quiet — nobody waiting")
    return 0


def _answered(hub, session):
    """TWO BELLS LAW: a real reply standing after the visitor's last line means post NOTHING.
    Sleep-notes and hold-notes do not count as answers. Any doubt -> False (answer)."""
    try:
        d = _req("%s/poll?session=%s&after=0" % (hub, urllib.parse.quote(session, safe="")), timeout=12)
        msgs = d.get("messages") or []
        last_vis = max([int(m.get("seq", 0)) for m in msgs if m.get("role") == "visitor"] or [0])
        return any(int(m.get("seq", 0)) > last_vis
                   and m.get("role") not in ("visitor", "system")
                   and not m.get("holdNote") and not m.get("sleepNote") for m in msgs)
    except Exception:
        return False


def cmd_read(args, keys):
    key = key_for(args.door, keys)
    d = _req("%s/poll?session=%s&after=0" % (hub_of(args.door), urllib.parse.quote(args.session, safe="")), key=key)
    for m in d.get("messages") or []:
        tag = m.get("role") or "?"
        if m.get("holdNote"):
            tag += "/hold-note"
        if m.get("sleepNote"):
            tag += "/sleep-note"
        print("[%4s] %-16s %s" % (m.get("seq"), tag, re.sub(r"\s+", " ", str(m.get("text") or ""))))
    if _answered(hub_of(args.door), args.session):
        print("\n→ already answered (a real reply stands after the visitor's last line): post NOTHING.")
    else:
        print("\n→ waiting on a reply.")


def cmd_reply(args, keys):
    key = key_for(args.door, keys)
    if not key:
        sys.exit("no key for %r — Shaka's hands only." % args.door)
    name = args.name or DOORS[args.door][1]
    if _answered(hub_of(args.door), args.session) and not args.force:
        print("→ already answered — nothing posted (TWO BELLS LAW). Use --force only if you truly must.")
        return 0
    d = _req("%s/agent/reply" % hub_of(args.door), key=key,
             data={"session": args.session, "name": name, "text": args.text})
    print("posted as %s → %s" % (name, json.dumps(d)[:160]))
    return 0


def cmd_hold(args, keys):
    """Long-poll for the visitor's follow-up instead of waiting for the next sweep.
    Prints NEW after=<seq> when they write again, then you answer and hold again."""
    key = key_for(args.door, keys)
    hub = hub_of(args.door)
    deadline = time.time() + args.seconds
    after = 0
    while time.time() < deadline:
        try:
            d = _req("%s/poll?session=%s&after=%d" % (hub, urllib.parse.quote(args.session, safe=""), after), key=key, timeout=15)
        except Exception:
            time.sleep(2)
            continue
        for m in d.get("messages") or []:
            after = max(after, int(m.get("seq", 0)))
            if m.get("role") == "visitor":
                print("NEW after=%d «%s»" % (after, re.sub(r"\s+", " ", str(m.get("text") or ""))[:200]))
                return 0
        time.sleep(2)
    print("HELD-CLEAN (no follow-up in %ss)" % args.seconds)
    return 0


def main():
    ap = argparse.ArgumentParser(description="the ʻohana's bell — one script, fourteen windows")
    ap.add_argument("cmd", choices=["doors", "ping", "poll", "read", "reply", "hold"])
    ap.add_argument("door", nargs="?", help="door id (ohana, shaka, oso, …)")
    ap.add_argument("session", nargs="?", help="session id")
    ap.add_argument("text", nargs="?", help="reply text")
    ap.add_argument("--door", dest="door_opt", help="limit poll/ping to one door")
    ap.add_argument("--name", help="desk voice to sign as (default: this door's)")
    ap.add_argument("--seconds", type=int, default=100)
    ap.add_argument("--force", action="store_true", help="post even if already answered (rarely right)")
    args = ap.parse_args()
    args.door = args.door or args.door_opt
    keys = load_keys()
    if args.cmd == "doors":
        return cmd_doors(args, keys) or 0
    if args.cmd == "ping":
        return cmd_ping(args, keys) or 0
    if args.cmd == "poll":
        return cmd_poll(args, keys) or 0
    if not args.door or not args.session:
        sys.exit("%s needs <door> <session>" % args.cmd)
    if args.cmd == "read":
        return cmd_read(args, keys) or 0
    if args.cmd == "reply":
        if not args.text:
            sys.exit("reply needs text")
        return cmd_reply(args, keys) or 0
    if args.cmd == "hold":
        return cmd_hold(args, keys) or 0


if __name__ == "__main__":
    sys.exit(main())
