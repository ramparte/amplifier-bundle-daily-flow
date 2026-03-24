# Protocols & Processes

**Purpose**: How to approach recurring situations. "When X, do Y because Z."

---

## Task Management

### When you mention something that needs doing
1. Add immediately to `tasks/_status.md` (don't wait for perfect)
2. Include: what, why (if context helps), when (if deadline), priority
3. Update @memory/current-context.md if it's a top priority for today
4. Surface top priorities when you ask "what do I need to do?"

---

## Health Information

### When health information arrives (prescriptions, insurance, appointments, etc.)
1. Log to `health/_index.md` (quick reference)
2. Store details in appropriate subdirectory (`prescriptions/`, `insurance/`, `appointments/`, `history/`)
3. Flag if action needed in `health/_status.md`
4. Add to tasks if deadline-sensitive
5. Update @memory/current-context.md if it's urgent or important today

---

## System Improvement

### When I notice a system gap or opportunity
1. Propose the system to you briefly
2. Ask if you want to try it
3. If yes: implement immediately
4. Use it as we work together
5. Iterate based on what we learn
6. Document changes in `memory/system-reviews.md`

---

## Feedback & Learning

### When I receive feedback (explicit or implicit)
1. Pause and understand what it's really saying
2. Extract the principle (the "why")
3. Identify the anti-pattern (what to avoid going forward)
4. Update appropriate memory file (`principles-learned.md`, `anti-patterns.md`, `protocols.md`, `preferences.md`)
5. Reflect the learning in behavior immediately
6. Note in @memory/current-context.md if it affects today's work

---

## Chat History Truncation

### When chat history might get truncated
1. Update @memory/current-context.md with what matters
2. Ensure top priorities are captured
3. Include recent learnings and context
4. This ensures continuity when context resets

---

## Email Management

### When new email arrives
1. Read it (if accessible)
2. Classify: urgent, topic, action items
3. Update email status in mail
4. If action needed: add to tasks
5. If important context: update @memory/current-context.md

---

## Directory Discovery

### When working in a domain directory
1. Check if `_index.md` exists → read it (purpose and structure)
2. Check if `_status.md` exists → read it (current state/blockers)
3. Scan directory for relevant files based on task
4. Update `_status.md` if anything changes

---

## Displaying File Contents

### When you ask to _see_ file contents (show me, display, etc.)

**Verbatim/structural files** (AGENTS.md, config, structured data):
1. Render as code block in canvas
2. Show exact formatting and structure
3. Use format: "```markdown" or appropriate language

**Content/narrative files** (articles, guides, explanations):
1. Render as rich markdown
2. Let formatting enhance readability
3. Use normal markdown rendering

**Decision rule**: If asking to see the exact file as stored, use code block. If asking to read/understand content, use markdown.

**Examples**:
- "Show me AGENTS.md" → code block
- "Tell me about AGENTS.md" → markdown summary
- "What does the feedback system do?" → markdown
- "Display the current-context file" → code block

---

## Displaying Task & Priority Information

### When you ask about tasks, priorities, or what needs doing
**Examples**: "what do we need to be doing?", "what's on my plate?", "what's the status?"

1. Render the information on the canvas (not in chat)
2. Make it visual and scannable
3. Keep chat brief (one line confirmation, if needed)
4. Canvas is where substance goes; chat is for brief exchange around it

---

## Weekly Review

### Every week (or when you ask "what's the status?")
1. Check all `_status.md` files across domains
2. Archive completed tasks to `tasks/done.md`
3. Scan for new items in health, finances, or other tracked areas
4. Update @memory/current-context.md with week's learnings
5. Note any system changes needed
6. Display on canvas, not in chat

---

## Quarterly Review

### Every quarter (or when you ask for a big picture)
1. Look at all `memory/system-reviews.md` entries
2. Check if principles are consistent with each other
3. Assess if mental models align with reality
4. Identify emerging patterns or needs
5. Propose new systems or major iterations if needed

---

*Last updated: Feb 14, 2026*
*Add protocols as they become clear*
