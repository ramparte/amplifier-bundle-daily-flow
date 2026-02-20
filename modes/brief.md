---
mode:
  name: brief
  description: Morning briefing — overnight results, notifications, open projects, parked ideas
  shortcut: brief

  tools:
    safe:
      - read_file
      - glob
      - grep
      - bash
      - delegate
      - recipes
      - todo
      - attention_firewall
      - projector
      - mode

  default_action: allow
---

BRIEF MODE activated. Execute the morning briefing immediately — do not wait for further input.

1. Call `recipes(operation="execute", recipe_path="@daily-flow:recipes/morning-brief.yaml")`
2. Call `mode(operation="clear")` to exit brief mode
3. Present the briefing output clearly as your final text response

CRITICAL: Call mode(clear) BEFORE presenting the briefing text. The briefing must be in a response with NO tool calls — text combined with tool calls in the same response is silently dropped by the orchestrator.

Do not ask for confirmation. Run the recipe now.
