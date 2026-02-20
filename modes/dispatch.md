---
mode:
  name: dispatch
  description: Task dispatch — opens parallel tmux sessions for numbered items from /brief
  shortcut: dispatch

  tools:
    safe:
      - bash
      - read_file
      - projector
      - recipes
      - mode

  default_action: allow
---

DISPATCH MODE activated. The user has specified tasks to dispatch (e.g. "1, 2, 3" or "1 and 3").

1. Identify the numbered items the user wants to dispatch from the morning briefing
2. Call `recipes(operation="execute", recipe_path="@daily-flow:recipes/dispatch.yaml", context={"items": "<items>"})`
3. Call `mode(operation="clear")` to exit dispatch mode
4. Present the dispatch results as your final text response

CRITICAL: Call mode(clear) BEFORE presenting results text. Text combined with tool calls in the same response is silently dropped by the orchestrator.

If no items were specified, ask "Which items from the briefing should I dispatch?"
