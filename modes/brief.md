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
2. Present the briefing output clearly
3. After presenting, call `mode(operation="clear")` to exit brief mode automatically

Do not ask for confirmation. Run the recipe now.
