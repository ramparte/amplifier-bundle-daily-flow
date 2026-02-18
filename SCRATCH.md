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

## Current Task
TASK-03+04+05+07: Wire all data sources into morning-brief.yaml recipe

### Data Sources
| Section | Tool | Operation | Notes |
|---|---|---|---|
| NOTIFICATIONS | attention_firewall | timeframe, hours=24 | SQLite at /mnt/c/Users/samschillace/.attention-firewall/notifications.db |
| TODAY | projector | get_status, list_tasks | Active/in-progress tasks |
| OVERNIGHT | projector | log_outcome + recent sessions | Tasks completed/stuck since last EOD |
| PARKED IDEAS | dev-memory:memory-retrieval | Search for parking-lot tag | Match against open projects for relevance |

### Recipe Architecture
Multi-step flat recipe, each step accumulates context:
1. get-notifications → attention_firewall
2. get-tasks → projector
3. get-overnight → projector outcomes
4. get-parked-ideas → dev-memory:memory-retrieval sub-agent
5. synthesize-brief → LLM synthesizes all into compact output

## Open Items
- [ ] TASK-03+04+05+07: Recipe wiring (in progress)
- [ ] TASK-06: Parking lot /idea capture command  
- [ ] TASK-08+09: /dispatch tmux implementation
- [ ] TASK-10-13: /eod implementation
- [ ] TASK-14: Projector outcome auto-wiring
- [ ] TASK-15: End-to-end test

## Known Constraints
- WSL2 environment
- attention_firewall DB at `/mnt/c/Users/samschillace/.attention-firewall/notifications.db`
- dev-memory at `~/amplifier-dev-memory/memory-store.yaml` — NEVER read directly, always delegate to dev-memory:memory-retrieval
- projector data at `~/.amplifier/projector/`
- Bundle active in my-amplifier as local include
