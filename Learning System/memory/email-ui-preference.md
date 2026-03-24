# Email UI Preference

**Purpose**: Preferred approach for email browsing and interaction

---

## Approach: Minimal List + Full Email Display

### Mail List View
- Clean, minimal a2ui surface with clickable items
- Organized by sections: Urgent, Recent, etc.
- Each item is a button that opens the full email
- No action buttons on list items (Read/Archive buttons removed)
- Just titles, no inline content

### Full Email View
- Display replaces the mail list (no dual view)
- Shows complete email content, cleanly formatted
- Minimal, focused on reading
- No buttons or actions in the UI

### Interaction Model
- Click an email → full view displays alone
- Use chat for actions: "archive", "back", "next", "add to reading list"
- "back" → returns to mail list
- "archive" → removes email and shows next one
- Keep it conversational, not UI-driven

### Why This Works
- Reduces visual clutter
- Focuses attention on reading
- Leverages chat for natural interaction
- Easy to navigate with simple commands
- No confusion about state (either viewing list or viewing email)

---

## A2UI Terminology Reminder
- **Card**: Boxed container component for grouped content
- **Button**: Clickable element with action parameters
- **Container**: Layout component that holds other components
- **Text**: Text content component

---

## Implementation Notes
- When user clicks email in list: clear a2ui surface, render display with full email
- When user says "back": render a2ui mail list, clear display
- Keep mail list items as simple buttons with action params (id, subject)
- Format full email in display with markdown for readability

---

*Last updated: Feb 16, 2026*
