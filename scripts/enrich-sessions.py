#!/usr/bin/env python3
"""
enrich-sessions.py — Build rich, action-oriented session summaries for projector.

Scans ~/.amplifier/projects/ for root sessions, reads transcripts,
calls Haiku for real summaries, and writes enriched outcomes to projector.

The goal: the system can answer "what's the state of project X" conversationally
because it has rich, action-oriented context — not lists for humans to read.

Usage:
    python3 enrich-sessions.py                # last 30 days, skip already-rich
    python3 enrich-sessions.py --since 7      # last 7 days
    python3 enrich-sessions.py --all          # everything
    python3 enrich-sessions.py --force        # re-summarize even rich entries
    python3 enrich-sessions.py --dry-run      # show what would be processed
    python3 enrich-sessions.py --project amplifier-distro  # single project
"""

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

AMPLIFIER_DIR = Path.home() / ".amplifier"
PROJECTS_DIR = AMPLIFIER_DIR / "projects"
PROJECTOR_DIR = AMPLIFIER_DIR / "projector" / "projects"
KEYS_FILE = AMPLIFIER_DIR / "keys.yaml"

MODEL = "claude-3-5-haiku-20241022"
API_TIMEOUT = 15  # seconds per call
MAX_MESSAGES = 20  # last N user/assistant messages to send
MAX_CONTENT_CHARS = 800  # per message, truncate long ones
RICH_THRESHOLD = 100  # chars — summaries longer than this are "rich"

SUMMARY_PROMPT = """You are summarizing an Amplifier AI coding session for a project management system.
The person using this system has ADHD — they need ACTION-ORIENTED context, not descriptions to read.

From the conversation below, extract:
1. ACCOMPLISHED: What was specifically built, fixed, or decided (file names, features, bugs)
2. PENDING: What's still incomplete, blocked, or needs follow-up
3. DECISIONS: Key technical or design decisions made
4. NEXT: The most obvious next step if this work continues

Rules:
- Be SPECIFIC: "Built Gmail OAuth bridge in oauth_setup.py" not "Worked on email integration"
- Be BRIEF: 2-4 sentences total, not a report
- Skip greetings, meta-commentary, tool invocations
- If the session is mostly exploration/research, say what was learned and what question remains
- If the session was short or trivial, say so in one sentence
- Format as a single paragraph, not bullet points

Respond with ONLY the summary paragraph, nothing else."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load_api_key():
    """Read ANTHROPIC_API_KEY from ~/.amplifier/keys.yaml."""
    if not KEYS_FILE.exists():
        print(f"ERROR: {KEYS_FILE} not found", file=sys.stderr)
        sys.exit(1)

    text = KEYS_FILE.read_text()
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("ANTHROPIC_API_KEY:"):
            val = line.split(":", 1)[1].strip().strip('"').strip("'")
            # Handle corrupted keys (duplicated concatenation)
            if val.count("sk-ant-api03-") > 1:
                parts = val.split("sk-ant-api03-")
                val = "sk-ant-api03-" + parts[1]
            return val

    print("ERROR: ANTHROPIC_API_KEY not found in keys.yaml", file=sys.stderr)
    sys.exit(1)


def extract_project_slug(working_dir):
    """Map working_dir to a project slug."""
    if not working_dir:
        return "unknown"
    if "/dev/ANext/" in working_dir:
        after = working_dir.split("/dev/ANext/")[-1]
        slug = after.split("/")[0]
        return slug if slug else "ANext"
    # Fall back to last path component
    slug = working_dir.rstrip("/").split("/")[-1]
    return slug if slug else "unknown"


def is_root_session(dirname):
    """Root sessions are plain UUIDs — no underscore (child/delegate sessions)."""
    return "_" not in dirname and len(dirname) == 36 and dirname.count("-") == 4


def read_transcript_messages(transcript_path):
    """Read last N user/assistant messages from transcript.jsonl, skip tool messages."""
    messages = []
    try:
        with open(transcript_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue

                role = msg.get("role", "")
                if role not in ("user", "assistant"):
                    continue

                content = msg.get("content", "")
                text = ""

                if isinstance(content, str):
                    text = content
                elif isinstance(content, list):
                    # Extract text blocks from assistant content
                    parts = []
                    for block in content:
                        if isinstance(block, dict):
                            t = block.get("text", "")
                            if t:
                                parts.append(t)
                    text = "\n".join(parts)

                if not text.strip():
                    continue

                # Truncate long messages
                if len(text) > MAX_CONTENT_CHARS:
                    text = text[:MAX_CONTENT_CHARS] + "..."

                messages.append({"role": role, "content": text})
    except Exception as e:
        print(f"  Warning: Could not read {transcript_path}: {e}", file=sys.stderr)
        return []

    # Return last N messages
    return messages[-MAX_MESSAGES:]


def call_haiku(api_key, messages, session_name=""):
    """Call Anthropic API with Haiku for a summary."""
    import http.client
    import ssl

    # Build the conversation for Haiku
    conversation_text = ""
    for msg in messages:
        role_label = "User" if msg["role"] == "user" else "Assistant"
        conversation_text += f"\n{role_label}: {msg['content']}\n"

    if session_name:
        conversation_text = f"Session name: {session_name}\n{conversation_text}"

    try:
        payload = json.dumps(
            {
                "model": MODEL,
                "max_tokens": 300,
                "messages": [
                    {
                        "role": "user",
                        "content": f"{SUMMARY_PROMPT}\n\n---\n\n{conversation_text}",
                    }
                ],
            }
        )

        ctx = ssl.create_default_context()
        conn = http.client.HTTPSConnection(
            "api.anthropic.com", timeout=API_TIMEOUT, context=ctx
        )
        conn.request(
            "POST",
            "/v1/messages",
            body=payload,
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
            },
        )
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        conn.close()

        if resp.status != 200:
            print(f"  API error {resp.status}: {body[:200]}", file=sys.stderr)
            return None

        data = json.loads(body)
        text_blocks = data.get("content", [])
        summary = ""
        for block in text_blocks:
            if block.get("type") == "text":
                summary += block.get("text", "")

        return summary.strip() if summary.strip() else None

    except Exception as e:
        print(f"  API call failed: {e}", file=sys.stderr)
        return None


def load_existing_outcomes(project_slug):
    """Load existing outcomes.jsonl for a project, keyed by session_id."""
    outcomes_file = PROJECTOR_DIR / project_slug / "outcomes.jsonl"
    records = {}
    if outcomes_file.exists():
        for line in outcomes_file.read_text().strip().split("\n"):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                sid = rec.get("session_id", "")
                if sid:
                    records[sid] = rec
            except json.JSONDecodeError:
                continue
    return records


def write_outcomes(project_slug, records):
    """Write outcomes.jsonl for a project."""
    out_dir = PROJECTOR_DIR / project_slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "outcomes.jsonl"

    # Sort by timestamp
    sorted_records = sorted(
        records.values(),
        key=lambda r: r.get("timestamp", ""),
    )

    with open(out_file, "w") as f:
        for rec in sorted_records:
            f.write(json.dumps(rec) + "\n")


def write_activity(project_slug, records):
    """Write activity.json for a project with recency metrics."""
    out_dir = PROJECTOR_DIR / project_slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "activity.json"

    now = datetime.now(timezone.utc)
    seven_days = now - timedelta(days=7)
    thirty_days = now - timedelta(days=30)

    sessions_7d = 0
    sessions_30d = 0
    last_session_at = ""
    last_session_summary = ""
    last_dt = None

    for rec in records.values():
        ts = rec.get("timestamp", "")
        if not ts:
            continue
        try:
            # Parse ISO format without dateutil dependency
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except Exception:
            continue

        if dt > seven_days:
            sessions_7d += 1
        if dt > thirty_days:
            sessions_30d += 1
        if last_dt is None or dt > last_dt:
            last_dt = dt
            last_session_at = ts
            last_session_summary = rec.get("summary", "")

    # Determine state
    if sessions_7d > 0:
        state = "active"
    elif sessions_30d > 0:
        state = "recent"
    else:
        state = "stale"

    activity = {
        "project": project_slug,
        "total_sessions": len(records),
        "sessions_last_7_days": sessions_7d,
        "sessions_last_30_days": sessions_30d,
        "last_session_at": last_session_at,
        "last_session_summary": last_session_summary[:300],
        "state": state,
        "indexed_at": now.isoformat(),
    }

    with open(out_file, "w") as f:
        json.dump(activity, f, indent=2)
        f.write("\n")


# ---------------------------------------------------------------------------
# Session discovery
# ---------------------------------------------------------------------------


def discover_sessions(since_days, project_filter):
    """Find all root sessions, optionally filtered by recency and project."""
    sessions = []
    cutoff = None
    if since_days is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=since_days)

    for proj_dir in sorted(PROJECTS_DIR.iterdir()):
        sess_dir = proj_dir / "sessions"
        if not sess_dir.exists():
            continue

        for sess in sess_dir.iterdir():
            if not sess.is_dir():
                continue
            if not is_root_session(sess.name):
                continue

            transcript = sess / "transcript.jsonl"
            metadata_file = sess / "metadata.json"

            if not transcript.exists():
                continue

            # Read metadata
            meta = {}
            if metadata_file.exists():
                try:
                    meta = json.loads(metadata_file.read_text())
                except Exception:
                    pass

            created = meta.get("created", "")
            working_dir = meta.get("working_dir", "")
            session_name = meta.get("name", "")
            session_id = meta.get("session_id", sess.name)
            turn_count = meta.get("turn_count", 0)
            model = meta.get("model", "")

            slug = extract_project_slug(working_dir)

            # Filter by project
            if project_filter and slug != project_filter:
                continue

            # Filter by recency
            if cutoff and created:
                try:
                    dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    if dt < cutoff:
                        continue
                except Exception:
                    pass

            sessions.append(
                {
                    "session_id": session_id,
                    "project_slug": slug,
                    "working_dir": working_dir,
                    "session_name": session_name,
                    "created": created,
                    "turn_count": turn_count,
                    "model": model,
                    "transcript_path": str(transcript),
                }
            )

    return sessions


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Enrich session summaries for projector"
    )
    parser.add_argument(
        "--since", type=int, default=30, help="Days to look back (default: 30)"
    )
    parser.add_argument(
        "--all", action="store_true", help="Process all sessions regardless of age"
    )
    parser.add_argument(
        "--force", action="store_true", help="Re-summarize even rich entries"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Show what would be processed"
    )
    parser.add_argument(
        "--project", type=str, default=None, help="Filter to single project slug"
    )
    args = parser.parse_args()

    since_days = None if args.all else args.since
    api_key = load_api_key()

    print(
        f"Discovering sessions (since={'all' if since_days is None else f'{since_days}d'})..."
    )
    sessions = discover_sessions(since_days, args.project)
    print(f"Found {len(sessions)} root sessions with transcripts\n")

    # Group by project
    by_project = {}
    for s in sessions:
        by_project.setdefault(s["project_slug"], []).append(s)

    # Load existing outcomes to check what needs enrichment
    to_process = []
    already_rich = 0
    for slug, sess_list in by_project.items():
        existing = load_existing_outcomes(slug)
        for s in sess_list:
            sid = s["session_id"]
            existing_rec = existing.get(sid, {})
            existing_summary = existing_rec.get("summary", "")

            if not args.force and len(existing_summary) > RICH_THRESHOLD:
                already_rich += 1
                continue

            to_process.append(s)

    print(f"Already rich (skipping): {already_rich}")
    print(f"Need enrichment: {len(to_process)}")

    if args.dry_run:
        print(f"\n{'=' * 60}")
        print("DRY RUN — would process these sessions:")
        print(f"{'=' * 60}")
        for slug in sorted(by_project.keys()):
            slug_sessions = [s for s in to_process if s["project_slug"] == slug]
            if not slug_sessions:
                continue
            print(f"\n  {slug} ({len(slug_sessions)} sessions):")
            for s in slug_sessions[:5]:
                name = s["session_name"] or "(unnamed)"
                created = s["created"][:10] if s["created"] else "?"
                print(f"    {s['session_id'][:8]}... {name[:60]} ({created})")
            if len(slug_sessions) > 5:
                print(f"    ... and {len(slug_sessions) - 5} more")
        return

    if not to_process:
        print("\nNothing to process. Use --force to re-summarize rich entries.")
        return

    # Process sessions
    print(f"\nEnriching {len(to_process)} sessions with Haiku...\n")
    enriched = 0
    failed = 0
    projects_touched = set()
    example_summaries = []

    for i, sess in enumerate(to_process):
        sid = sess["session_id"]
        slug = sess["project_slug"]
        name = sess["session_name"] or "(unnamed)"

        progress = f"[{i + 1}/{len(to_process)}]"
        print(f"  {progress} {slug}/{sid[:8]}... {name[:50]}", end="", flush=True)

        # Read transcript
        messages = read_transcript_messages(Path(sess["transcript_path"]))
        if not messages:
            print(" — no messages, skipping")
            continue

        # Call Haiku
        summary = call_haiku(api_key, messages, name)
        if not summary:
            print(" — FAILED")
            failed += 1
            continue

        # Build outcome record
        record = {
            "timestamp": sess["created"] or datetime.now(timezone.utc).isoformat(),
            "session_id": sid,
            "project": slug,
            "summary": summary,
            "model": sess["model"],
            "turn_count": sess["turn_count"],
            "working_dir": sess["working_dir"],
            "tasks_completed": [],
            "tasks_created": [],
            "enriched_at": datetime.now(timezone.utc).isoformat(),
            "enriched_by": MODEL,
        }

        # Merge into existing outcomes
        existing = load_existing_outcomes(slug)
        existing[sid] = record
        write_outcomes(slug, existing)
        projects_touched.add(slug)
        enriched += 1

        # Keep examples for report
        if len(example_summaries) < 5:
            example_summaries.append(
                {
                    "project": slug,
                    "name": name,
                    "summary": summary,
                }
            )

        print(f" — OK ({len(summary)} chars)")

        # Small delay to avoid rate limiting
        time.sleep(0.1)

    # Update activity.json for all touched projects
    print(f"\nUpdating activity.json for {len(projects_touched)} projects...")
    for slug in projects_touched:
        records = load_existing_outcomes(slug)
        write_activity(slug, records)
        print(f"  {slug}: {len(records)} total outcomes")

    # Also update activity for projects we skipped (they have existing data)
    for slug in by_project:
        if slug not in projects_touched:
            records = load_existing_outcomes(slug)
            if records:
                write_activity(slug, records)

    # Report
    print(f"\n{'=' * 60}")
    print("ENRICHMENT COMPLETE")
    print(f"{'=' * 60}")
    print(f"  Enriched:  {enriched}")
    print(f"  Failed:    {failed}")
    print(f"  Skipped:   {already_rich} (already rich)")
    print(f"  Projects:  {', '.join(sorted(projects_touched))}")

    if example_summaries:
        print(f"\n{'=' * 60}")
        print("EXAMPLE SUMMARIES")
        print(f"{'=' * 60}")
        for ex in example_summaries:
            print(f"\n  [{ex['project']}] {ex['name']}")
            print(f"  {ex['summary']}")


if __name__ == "__main__":
    main()
