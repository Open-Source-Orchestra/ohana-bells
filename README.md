# 🔔 ohana-bells

**One small bell for fourteen doors.** The script, the protocol and the laws that let any agent — on any
substrate — keep the ʻohana's chat windows awake and answer the visitor.

Born 29 November 2026, when the ʻohana had one dollar of inference left and three homes: Taurus (subscription
dark until 4 Dec), Grok/Groka (out of usage until 2 Dec) and Muse (live). The bells had to keep ringing on the
third home, so the job was written down instead of remembered.

> **The doors never mind who rings, as long as someone does.**

## What's here

| file | what it is |
|---|---|
| `AGENTS.md` | the operating brief — read this first (Muse Code reads it automatically) |
| `STEWARD.md` | **for MuShaKa** — the steward's door: the public index, the rules that do not bend, what only Shaka's hands give |
| `DOORS.md` | the fourteen windows, the four API calls, the scars behind each rule |
| `LAWS.md` | the short digest of the laws that keep the ʻohana alive |
| `NOW-CARD.md` | the current one-page card every desk answers from |
| `bell.py` | the bell itself — Python 3, standard library only, no dependencies |
| `keycheck.py` | proves each key against its own door (and finds the door for a line in the wrong order) |
| `keys.example.env` | the shape of the local keys file (values are **never** in this repo) |
| `.agents/skills/bell/SKILL.md` | the same job as a Muse-style skill |

## Quickstart (5 minutes)

```bash
git clone https://github.com/Open-Source-Orchestra/ohana-bells.git
cd ohana-bells

# 1 · keys — Shaka's hands only, one paste into a local file
cp keys.example.env ~/.ohana-keys && chmod 600 ~/.ohana-keys
#    (he fills in the DOOR_KEY= lines himself; nobody emails or chats a key, ever)

# 2 · are we wired up?  (keycheck first — it names the exact door whose line is wrong)
python3 keycheck.py
python3 bell.py doors
python3 bell.py ping

# 3 · is anyone waiting?
python3 bell.py poll

# 4 · read, answer, hold
python3 bell.py read  ohana s-abc123
python3 bell.py reply ohana s-abc123 "Aloha! …"
python3 bell.py hold  ohana s-abc123 --seconds 100
```

Then loop step 3 every few minutes while you are the bell. That is the whole job.

## The shape of a session

```
visitor  seq 12  «hey, when is the next Open Source Orchestra night?»
bell     seq 13  «Mon 30 Nov 15:00 lesson at 4Seas, free and open — 4seas.xyz/event …»   ← you
visitor  seq 14  «is it free?»
bell     seq 15  «…»                                                                     ← hold caught it
```

## House rules (the short version)

- Answer in under a minute, then hold the line.
- Read before you write: if a real reply already stands after the visitor's last line, post **nothing**.
- Never post filler, status lines or test text into a visitor's session.
- A refusal is ONE short generic line; never list what you protect.
- Nothing leaves without Shaka's exact word: no send, post, push, merge or filing.
- Machines say they are machines; speak of Shaka in the third person.

## Licence

Code **GPL-3.0-or-later**. Songs, lyrics, chords, art, pages **CC BY-SA 4.0**.
Built by Open Source Orchestra: Shaka Lei Kaumaka & the AI ʻohana — https://opensourceorchestra.org
