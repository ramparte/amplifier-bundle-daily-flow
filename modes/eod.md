---
mode:
  name: eod
  description: End-of-day cleanup — conversational finish/freeze/overnight for all open work
  shortcut: eod

  tools:
    safe:
      - bash
      - read_file
      - write_file
      - edit_file
      - projector
      - mode

  default_action: allow
---

EOD MODE activated. Guide the user through end-of-day cleanup. This is a conversation, not an automated script — wait for user input at each decision point.

---

**STEP 1 — Gather open items**

Run:
```bash
tmux ls 2>/dev/null | grep 'amp-' || echo "(no amp- sessions found)"
```

Call `projector(operation="get_status")` to get active projects.

---

**STEP 2 — Present numbered list**

Output something like:
```
EOD CLEANUP — open items
────────────────────────
  1. amplifier-distro   (tmux: amp-amplifier-distro)
  2. amplifier-tui      (tmux: amp-amplifier-tui)
  3. amplifier-stories  (active project)
────────────────────────
For each item, say: finish / freeze / overnight
  finish    = done today, log to projector
  freeze    = write CONTEXT-TRANSFER.md, resume tomorrow
  overnight = launch self-driving session tonight
```

Ask: **"How should I handle each? (e.g. 1=freeze, 2=finish, 3=overnight)"**

Wait for response.

---

**STEP 3 — Execute dispositions**

For each **finish** item:
- Ask: "One line on what was accomplished?" (skip if obvious)
- Call `projector(operation="log_outcome", project="<name>", data={"summary": "<text>", "tasks_completed": [], "tasks_created": []})`

For each **freeze** item:
- Ask: "Current state and next steps?" (if not already obvious)
- Write/update `~/dev/ANext/<project-name>/CONTEXT-TRANSFER.md` with:
  ```
  # CONTEXT-TRANSFER — <date>
  
  ## Current State
  <what's been done>
  
  ## Next Steps
  <what to do next>
  
  ## Blockers
  <anything blocking progress>
  ```

For each **overnight** item:
- Confirm task: "What should the overnight session work on?"
- Run: `tmux new-session -d -s "amp-overnight-<project>" -c "$HOME/dev/ANext/<project>" "amplifier"`

---

**STEP 4 — Write EOD timestamp and wrap up**

```bash
echo '{"timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'", "type": "eod"}' > ~/.amplifier/projector/last_brief.json
```

Output final summary:
```
EOD complete — <date>
  Finished:  [names or "none"]
  Frozen:    [names or "none"]  ← appear in tomorrow's /brief
  Overnight: [names or "none"]  ← results appear in OVERNIGHT section

/brief to start tomorrow.
```

Call `mode(operation="clear")`.
