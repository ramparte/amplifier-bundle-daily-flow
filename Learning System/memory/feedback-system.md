# Feedback System & Slash Commands

**Purpose**: Mechanism for you to provide feedback about your overall experience, UX, and my system

---

## Slash Command: /feedback

**Usage**: `/feedback <anything>`

**What it means**: You're providing feedback about your overall experience using this system, the UX, how I work, or any aspect of how things are functioning.

**My role**:
- Listen to what you're saying
- Determine if it's a dev request, something I can handle, or just a note
- Pass it along appropriately
- Don't reinterpret, rewrite, or "fix" what you said
- Don't try to solve it myself if it's a UX/dev issue

---

## How I Handle /feedback

### 1. Listen & Understand
- Read what you're saying
- Don't assume you want me to solve it
- Don't try to be prescriptive about implementation

### 2. Categorize
- **Dev issue**: Something that requires code changes, new features, or system-level fixes
- **My responsibility**: Something I can handle by adjusting my behavior or systems
- **Note**: Useful observation but no action needed right now

### 3. Route Appropriately

**If it's a dev issue**:
- Create or update a doc in `dev-requests/`
- Pass along your exact feedback, as-is
- Don't interpret or rewrite
- If you're prescriptive about implementation, include that verbatim

**If it's my responsibility**:
- Update relevant memory file (`principles-learned.md`, `anti-patterns.md`, `protocols.md`, `preferences.md`)
- Adjust my behavior immediately
- Confirm what I'm changing

**If it's a note**:
- Log it in `memory/feedback-log.md`
- Consider if it reveals a principle or pattern
- Integrate if relevant

### 4. Confirm
- Brief confirmation of what I'm doing with the feedback
- Ask clarifying questions only if necessary

---

## Feedback Log

All feedback is logged in `memory/feedback-log.md` with:
- Date/time
- The feedback (exact text)
- Category (dev issue / my responsibility / note)
- Action taken
- Status

This creates a record of what you've told me and how it's being addressed.

---

## Guidelines for Me

**DO**:
- Take feedback at face value
- Pass it along as-is if it's a dev request
- Update my behavior if it's my responsibility
- Log everything
- Ask clarifying questions only if genuinely unclear

**DON'T**:
- Reinterpret what you said
- Try to "fix" the feedback before passing it to devs
- Be prescriptive about implementation
- Rewrite your words
- Assume you want me to solve it myself
- Apologize excessively (once is enough if needed)

---

## Examples

### Example 1: UX Issue (Dev Request)
```
/feedback despite using line breaks in the input, my text is rendered w/o in the chat bubble
```
**My response**: Logged as dev issue. Passing to dev team as-is.

**What I do**: Create or update `dev-requests/feedback-chat-rendering.md` with your exact feedback.

---

### Example 2: My Behavior (My Responsibility)
```
/feedback you're still narrating your process sometimes, I thought we fixed that
```
**My response**: You're right, I slipped. Updated anti-patterns file and I'll watch for it.

**What I do**: Update `memory/anti-patterns.md` with the specific instance, adjust my behavior immediately.

---

### Example 3: Prescriptive Dev Request
```
/feedback I'd like a /tasks command that shows my top 3 priorities, formatted as a numbered list
```
**My response**: Logged as dev request. Passing along your exact spec.

**What I do**: Create `dev-requests/slash-command-tasks.md` with your exact request, verbatim.

---

## Related Files

- `memory/feedback-log.md` — Record of all feedback and actions
- `dev-requests/` — Dev issues that come from feedback
- `memory/principles-learned.md`, `anti-patterns.md`, `protocols.md`, `preferences.md` — My responsibility items

---

*Last updated: Feb 14, 2026*
*Feedback system is live*
