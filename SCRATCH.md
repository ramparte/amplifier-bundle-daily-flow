# Daily Flow Bundle — Working Notes

## Spike Decisions (Locked)

### SPIKE-01: Slash command mechanism → MODES with shortcut:
Custom slash commands use the Mode system with `shortcut:` field in frontmatter.
- `/brief` = `modes/brief.md` with `shortcut: brief`
- `/dispatch` = `modes/dispatch.md` with `shortcut: dispatch`
- `/eod` = `modes/eod.md` with `shortcut: eod`
- Modes auto-activate and run the recipe immediately via `recipes` tool call

### SPIKE-02: Terminal dispatch → TMUX
VS Code IPC is a dead end (`code --command` flag does not exist, IPC socket rejects
`sendCommand`). tmux 3.4 is installed at `/usr/bin/tmux`. All `/dispatch` session
launching uses tmux.

Pattern:
```bash
tmux new-session -d -s amp-dispatch-N -c <project_dir> "amplifier"
```

## Build Status (2026-02-17)

All Phase 1 tasks built and structurally validated. **Live test pending.**

### What was built

| Command | File | Status |
|---|---|---|
| `/brief` | `modes/brief.md` + `recipes/morning-brief.yaml` | Structurally valid |
| `/dispatch` | `modes/dispatch.md` + `recipes/dispatch.yaml` | Structurally valid |
| `/eod` | `modes/eod.md` (conversational) | Structurally valid |
| `/idea` | `modes/idea.md` | Structurally valid |

### Structural validation results
- All 4 YAML files: OK
- All 4 mode frontmatter: OK (shortcut + mode tool in safe lists + @ prefix on recipe paths)
- bundle.md include syntax: `behavior: ./behaviors/daily-flow.yaml` ✓
- my-amplifier integration: `bundle: ~/dev/ANext/amplifier-bundle-daily-flow` ✓
- Git: 3 commits (scaffold → bug fixes → idea+eod)

### TASK-14 status: already done
hooks-projector has a `session:end` hook that auto-logs outcomes.jsonl.
Already wired via my-amplifier → projector bundle → projector-policy behavior.
Summary quality is terse (session ID prefix) unless /eod logs explicitly.

### Known issues from antagonistic review (all fixed)
- ✓ mode tool added to all mode files
- ✓ @ prefix added to recipe paths  
- ✓ bundle.md include syntax fixed (behavior: not bundle:)
- ✓ duplicate context include removed
- ✓ {{session.started}} → explicit date capture step
- ✓ mode: ANALYZE step key removed
- ✓ synthesize-brief on_error: stop

## Next: Live Test (TASK-15)

Shadow testing not yet performed. Before saying "done":
1. Start amplifier: `cd ~/dev/ANext && amplifier`
2. Type `/brief` → should activate brief mode and run morning-brief.yaml
3. Type `/idea test idea` → should write to dev-memory and return fit suggestion
4. Type `/dispatch 1` → should read last_brief_items.json (or say "run /brief first")
5. Type `/eod` → should show tmux session list + ask for dispositions

If bundle fails to load, check: `amplifier --doctor` or look at bundle load errors.

## Known Constraints
- WSL2 environment
- attention_firewall DB at `/mnt/c/Users/samschillace/.attention-firewall/notifications.db`
- dev-memory at `~/amplifier-dev-memory/memory-store.yaml` — NEVER read directly, always delegate to dev-memory:memory-retrieval
- projector data at `~/.amplifier/projector/`
- Bundle active in my-amplifier as local include
