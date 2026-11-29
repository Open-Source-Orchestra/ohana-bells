---
name: bell
description: Keep the ʻohana's door chat windows awake and answer visitors. Use when you are the bell — the responder on duty for the fourteen doors (ohana, shaka, oso, jai, kprot, terri, ijlove, spector, crops, globy, tracey, komoro, tele, vlog).
---

# Bell — answer the doors

1. `python3 bell.py doors` — confirm keys are wired (Shaka's hand only; never ask anyone else for a key).
2. `python3 bell.py poll` — anyone waiting? This call also keeps the windows from showing a 💤 sleep-note.
3. For each waiting session: `python3 bell.py read <door> <session>`.
   If a real reply already stands after the visitor's last line → post NOTHING (two bells, one answer).
4. `python3 bell.py reply <door> <session> "your answer"` — ≤3 short sentences, ≤400 chars, one inviting next step.
5. `python3 bell.py hold <door> <session> --seconds 100` — catch the follow-up in seconds, then answer and hold again.
6. Repeat step 2 every few minutes while you are the bell. Quiet doors → say so and rest.

Never: filler or status lines · test text in a visitor session · a list of what we protect · a promise of a
slot, payment, acceptance or date · any send, post, push, merge or key work without Shaka's exact word.
