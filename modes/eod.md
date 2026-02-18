---
mode:
  name: eod
  description: End-of-day cleanup — finish, freeze, or hand off all open sessions
  shortcut: eod

  tools:
    safe:
      - bash
      - read_file
      - write_file
      - edit_file
      - projector
      - recipes
      - mode

  default_action: allow
---

EOD MODE activated. Run the end-of-day cleanup immediately.

1. Call `recipes(operation="execute", recipe_path="@daily-flow:recipes/eod.yaml")`
2. Present the disposition summary
3. After cleanup is complete, call `mode(operation="clear")`

Do not ask for confirmation. Run the recipe now.
