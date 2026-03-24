# Feedback Log

**Purpose**: UX and interaction feedback integrated continuously

---

## Canvas Consistency

**Feedback**: When making changes to email/tasks/etc that are reflected on canvas, update the canvas immediately after the operation.

**Why**: Canvas should always show current state. If I archive 3 emails, the canvas should update to show 6 unread instead of 9.

**Implementation**: After any operation that changes displayed data, refresh the canvas or acknowledge the change visually.

**Status**: Implementing

---

## Links Always Open in New Tab

**Feedback**: When giving links to follow, always use `target="_blank"`. Markdown syntax `{:target="_blank"}` doesn't work in display renderer.

**Why**: Prevents losing context or getting stuck on external pages.

**Implementation**: Use HTML format with `<a href="url" target="_blank">text</a>` for links that need to open in new tabs. Markdown format only works for simple links without target attributes.

**Status**: Implementing

---

## Direct Navigation to Specific Items

**Feedback**: When user references a specific item (e.g., "take care of that WECU payment"), go directly to that item. Don't show the list or intermediate context above it.

**Why**: User has already identified what they want. Extra navigation is friction.

**Implementation**: When user says "deal with X", fetch and display X directly. Skip any list/overview views. Use context from prior messages to identify what they mean.

**Status**: Implementing

---

*Last updated: Feb 16, 2026*
