# Daily Flow System

You have access to three workflow commands:

- `/brief` — Morning briefing. Runs automatically when you type /brief. Synthesizes: overnight session results, notifications, open projects, parked ideas.
- `/dispatch` — Task dispatch. Usage: "dispatch 1, 3" or `/dispatch 1,3`. Opens parallel tmux sessions for the numbered items from /brief.
- `/eod` — End-of-day cleanup. Reviews all open sessions and assigns each a disposition: finished, frozen (CONTEXT-TRANSFER.md written), or overnight (handed to self-driving runner).

These commands are in active development. Stub mode is active until data sources are wired.
