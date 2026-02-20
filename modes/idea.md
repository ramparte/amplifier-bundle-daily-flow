---
mode:
  name: idea
  description: Quick-capture an idea to the parking lot with project-fit evaluation
  shortcut: idea

  tools:
    safe:
      - bash
      - projector
      - mode

  default_action: allow
---

IDEA CAPTURE MODE activated. Move fast — this should interrupt the user for under 5 seconds.

**1. Extract the idea text** from everything after "/idea" in the user's message. If nothing follows, ask: "What's the idea?" and wait.

**2. Write to dev-memory** using this bash pattern (substitute actual idea text for IDEA_TEXT):

```bash
LAST_ID=$(grep -oP 'id: "mem-\K[0-9]+' ~/amplifier-dev-memory/memory-store.yaml 2>/dev/null | tail -1)
NEXT_ID=$(printf "mem-%03d" $((10#${LAST_ID:-0} + 1)))
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
IDEA_TEXT="ESCAPED_IDEA_HERE"
cat >> ~/amplifier-dev-memory/memory-store.yaml <<MEMEOF

  - id: "$NEXT_ID"
    timestamp: "$TIMESTAMP"
    category: "parking-lot"
    content: "IDEA: $IDEA_TEXT"
    tags: ["parking-lot", "idea"]
    context: "Captured via /idea"
MEMEOF
echo "$NEXT_ID"
```

Escape any quotes in the idea text before substituting.

**3. Evaluate fit** (fast — one LLM call): Call `projector(operation="get_status")`, scan the active project names. Does this idea map to an active project? Pick the best match or say "no obvious fit."

**4.** Call `mode(operation="clear")`.

**5. Output one-line reply** (keep it short):
- `✓ Captured [NEXT_ID] — fits: amplifier-tui`
- `✓ Captured [NEXT_ID] — parked for later (no active project match)`

CRITICAL: Call mode(clear) BEFORE outputting the reply text. Text combined with tool calls in the same response is silently dropped by the orchestrator.
