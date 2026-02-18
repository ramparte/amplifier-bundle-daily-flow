#!/usr/bin/env python3
"""Batch-index all Amplifier sessions into projector outcomes.

Reads session metadata (name, description, timestamps) from
~/.amplifier/projects/ and writes enriched outcomes to projector.

No LLM calls needed for sessions that already have name+description
(~95% of sessions). Only sessions missing descriptions get flagged
for future Haiku summarization.

Usage:
    python3 batch-index.py              # Index all sessions
    python3 batch-index.py --dry-run    # Show what would be indexed
    python3 batch-index.py --since 7    # Only sessions from last N days
"""

import json
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

SESSIONS_ROOT = Path.home() / ".amplifier" / "projects"
PROJECTOR_ROOT = Path.home() / ".amplifier" / "projector" / "projects"
ANEXT_ROOT = Path.home() / "dev" / "ANext"


def is_root_session(session_dir: Path) -> bool:
    """Root sessions are bare UUIDs. Child sessions contain '_'."""
    name = session_dir.name
    # Child sessions have pattern: uuid_agent-name or uuid-span_agent-name
    return "_" not in name


def read_metadata(session_dir: Path) -> dict | None:
    """Read metadata.json, return None if missing/invalid."""
    meta_file = session_dir / "metadata.json"
    if not meta_file.exists():
        return None
    try:
        return json.loads(meta_file.read_text())
    except (json.JSONDecodeError, OSError):
        return None


def working_dir_to_project_slug(working_dir: str) -> str | None:
    """Extract project slug from working_dir path.

    /home/samschillace/dev/ANext/amplifier-distro → amplifier-distro
    /home/samschillace/dev/ANext/amplifier-core   → amplifier-core
    """
    if not working_dir:
        return None
    path = Path(working_dir)
    # Check if it's under ANext
    try:
        relative = path.relative_to(ANEXT_ROOT)
        # Take just the first path component
        return str(relative).split("/")[0]
    except ValueError:
        # Not under ANext — use the directory name
        return path.name


def load_existing_outcomes(project_slug: str) -> set[str]:
    """Load session IDs already in outcomes.jsonl to avoid duplicates."""
    outcomes_file = PROJECTOR_ROOT / project_slug / "outcomes.jsonl"
    existing = set()
    if outcomes_file.exists():
        for line in outcomes_file.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                sid = record.get("session_id", "")
                if sid:
                    existing.add(sid)
            except json.JSONDecodeError:
                continue
    return existing


def write_outcome(project_slug: str, record: dict) -> bool:
    """Append an outcome record to the project's outcomes.jsonl."""
    project_dir = PROJECTOR_ROOT / project_slug
    project_dir.mkdir(parents=True, exist_ok=True)
    outcomes_file = project_dir / "outcomes.jsonl"
    try:
        with outcomes_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, separators=(",", ":")) + "\n")
        return True
    except OSError:
        return False


def write_activity(project_slug: str, activity: dict):
    """Write activity summary for a project."""
    project_dir = PROJECTOR_ROOT / project_slug
    project_dir.mkdir(parents=True, exist_ok=True)
    activity_file = project_dir / "activity.json"
    activity_file.write_text(json.dumps(activity, indent=2))


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Batch-index Amplifier sessions into projector"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Show what would be indexed"
    )
    parser.add_argument(
        "--since",
        type=int,
        default=0,
        help="Only index sessions from last N days (0=all)",
    )
    args = parser.parse_args()

    cutoff = None
    if args.since > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=args.since)

    # Scan all session directories
    sessions_by_project: dict[str, list[dict]] = {}
    skipped_child = 0
    skipped_no_meta = 0
    skipped_no_project = 0
    skipped_old = 0
    total_scanned = 0

    if not SESSIONS_ROOT.exists():
        print(f"Sessions root not found: {SESSIONS_ROOT}")
        sys.exit(1)

    for project_dir in sorted(SESSIONS_ROOT.iterdir()):
        if not project_dir.is_dir():
            continue
        sessions_dir = project_dir / "sessions"
        if not sessions_dir.exists():
            continue

        for session_dir in sorted(sessions_dir.iterdir()):
            if not session_dir.is_dir():
                continue
            total_scanned += 1

            # Skip child sessions
            if not is_root_session(session_dir):
                skipped_child += 1
                continue

            # Read metadata
            meta = read_metadata(session_dir)
            if not meta:
                skipped_no_meta += 1
                continue

            # Check date cutoff
            created_str = meta.get("created", "")
            if cutoff and created_str:
                try:
                    created = datetime.fromisoformat(created_str)
                    if created < cutoff:
                        skipped_old += 1
                        continue
                except (ValueError, TypeError):
                    pass

            # Map to project
            working_dir = meta.get("working_dir", "")
            slug = working_dir_to_project_slug(working_dir)
            if not slug:
                skipped_no_project += 1
                continue

            # Collect
            sessions_by_project.setdefault(slug, []).append(meta)

    # Process each project
    total_indexed = 0
    total_skipped_existing = 0
    total_missing_description = 0
    project_summaries = []

    for slug in sorted(sessions_by_project.keys()):
        sessions = sessions_by_project[slug]
        existing_ids = load_existing_outcomes(slug) if not args.dry_run else set()

        # Sort by created timestamp (newest first)
        sessions.sort(
            key=lambda s: s.get("created", ""),
            reverse=True,
        )

        indexed_this_project = 0
        for meta in sessions:
            session_id = meta.get("session_id", "")
            if session_id in existing_ids:
                total_skipped_existing += 1
                continue

            # Build summary from name + description
            name = meta.get("name", "")
            description = meta.get("description", "")
            if name and description:
                summary = f"{name}. {description}"
            elif name:
                summary = name
            elif description:
                summary = description
            else:
                summary = f"Session {session_id[:8]}..."
                total_missing_description += 1

            record = {
                "timestamp": meta.get(
                    "created", datetime.now(timezone.utc).isoformat()
                ),
                "session_id": session_id,
                "project": slug,
                "summary": summary,
                "model": meta.get("model", ""),
                "turn_count": meta.get("turn_count", 0),
                "working_dir": meta.get("working_dir", ""),
                "tasks_completed": [],
                "tasks_created": [],
            }

            if not args.dry_run:
                write_outcome(slug, record)

            indexed_this_project += 1
            total_indexed += 1

        # Activity summary
        if sessions:
            newest = sessions[0]

            now = datetime.now(timezone.utc)
            last_7_days = sum(
                1
                for s in sessions
                if s.get("created")
                and (now - datetime.fromisoformat(s["created"])).days <= 7
            )

            activity = {
                "project": slug,
                "total_sessions": len(sessions),
                "sessions_last_7_days": last_7_days,
                "last_session_at": newest.get("created", ""),
                "last_session_name": newest.get("name", ""),
                "last_session_summary": newest.get("description", ""),
                "models_used": list(
                    set(s.get("model", "") for s in sessions if s.get("model"))
                ),
                "indexed_at": now.isoformat(timespec="seconds"),
            }

            if not args.dry_run:
                write_activity(slug, activity)

            project_summaries.append(activity)

    # Print report
    print(
        f"""
{"DRY RUN - " if args.dry_run else ""}Session Indexing Report
{"=" * 50}

Scanned:            {total_scanned} session directories
  Skipped (child):  {skipped_child}
  Skipped (no meta):{skipped_no_meta}
  Skipped (no proj):{skipped_no_project}
  {"Skipped (too old): " + str(skipped_old) if cutoff else ""}

Indexed:            {total_indexed} sessions across {len(sessions_by_project)} projects
  Already existed:  {total_skipped_existing}
  Missing desc:     {total_missing_description} (could benefit from Haiku summarization)

Projects by activity (last 7 days):"""
    )

    # Sort by recent activity
    project_summaries.sort(key=lambda p: p.get("sessions_last_7_days", 0), reverse=True)
    for p in project_summaries[:20]:
        recent = p["sessions_last_7_days"]
        total = p["total_sessions"]
        name = p.get("last_session_name", "")
        marker = (
            "***" if recent > 5 else "**" if recent > 2 else "*" if recent > 0 else " "
        )
        print(
            f"  {marker:3s} {p['project']:40s} {recent:3d}/7d  {total:4d} total  {name}"
        )

    if total_missing_description > 0:
        print(f"\n{total_missing_description} sessions have no description.")
        print("Run with --summarize to call Haiku for those (not yet implemented).")


if __name__ == "__main__":
    main()
