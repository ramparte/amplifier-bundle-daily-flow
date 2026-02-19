#!/usr/bin/env python3
"""
categorize-sessions.py — Re-file uncategorized sessions to their correct projects.

Sessions that ran from ~/dev/ANext (the root) got filed as "unknown", "ANext", or "."
in projector. This script reads the existing summary (or transcript if summary is thin),
asks Haiku which project each session belongs to, and re-files them.

Usage:
    python3 categorize-sessions.py --dry-run     # preview what would change
    python3 categorize-sessions.py               # do it for real
    python3 categorize-sessions.py --source unknown   # only re-file "unknown" bucket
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
API_TIMEOUT = 15
MAX_MESSAGES = 15  # transcript messages to read if summary is thin
MAX_CONTENT_CHARS = 800
THIN_THRESHOLD = 80  # summaries shorter than this need transcript reading

# Source buckets to scan for uncategorized sessions
UNCATEGORIZED_SLUGS = ["unknown", "ANext", "."]


# ---------------------------------------------------------------------------
# Helpers (shared patterns with enrich-sessions.py)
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
            if val.count("sk-ant-api03-") > 1:
                parts = val.split("sk-ant-api03-")
                val = "sk-ant-api03-" + parts[1]
            return val

    print("ERROR: ANTHROPIC_API_KEY not found in keys.yaml", file=sys.stderr)
    sys.exit(1)


def load_known_projects():
    """Build a reference dict of known projects from projector."""
    projects = {}
    for proj_dir in sorted(PROJECTOR_DIR.iterdir()):
        if not proj_dir.is_dir():
            continue
        slug = proj_dir.name
        # Skip the uncategorized buckets themselves
        if slug in UNCATEGORIZED_SLUGS:
            continue
        # Skip tmp dirs and other noise
        if slug.startswith("tmp.") or slug in ("outcomes.jsonl", "activity.json"):
            continue

        description = slug  # fallback
        yaml_file = proj_dir / "project.yaml"
        if yaml_file.exists():
            text = yaml_file.read_text()
            # Simple YAML parsing — extract description field
            for line in text.split("\n"):
                if line.startswith("description:"):
                    desc = (
                        line.split(":", 1)[1].strip().strip(">").strip("'").strip('"')
                    )
                    if desc:
                        description = desc
                    else:
                        # Multi-line description, grab next few lines
                        idx = text.index("description:")
                        rest = text[idx:].split("\n")[1:4]
                        description = " ".join(
                            line.strip()
                            for line in rest
                            if line.strip()
                            and not line.strip().startswith(
                                ("repos:", "people:", "status:", "tags:", "name:")
                            )
                        )
                    break

        projects[slug] = description[:200]
    return projects


def load_outcomes(slug):
    """Load outcomes.jsonl for a project, keyed by session_id."""
    outcomes_file = PROJECTOR_DIR / slug / "outcomes.jsonl"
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


def write_outcomes(slug, records):
    """Write outcomes.jsonl for a project."""
    out_dir = PROJECTOR_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "outcomes.jsonl"

    sorted_records = sorted(
        records.values(),
        key=lambda r: r.get("timestamp", ""),
    )

    with open(out_file, "w") as f:
        for rec in sorted_records:
            f.write(json.dumps(rec) + "\n")


def write_activity(slug, records):
    """Write activity.json for a project with recency metrics."""
    out_dir = PROJECTOR_DIR / slug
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

    if sessions_7d > 0:
        state = "active"
    elif sessions_30d > 0:
        state = "recent"
    else:
        state = "stale"

    activity = {
        "project": slug,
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


def find_transcript(session_id):
    """Find transcript.jsonl for a session by searching project dirs."""
    for proj_dir in PROJECTS_DIR.iterdir():
        sess_dir = proj_dir / "sessions" / session_id
        transcript = sess_dir / "transcript.jsonl"
        if transcript.exists():
            return transcript
    return None


def read_transcript_messages(transcript_path):
    """Read last N user/assistant messages from transcript.jsonl."""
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
                    parts = []
                    for block in content:
                        if isinstance(block, dict):
                            t = block.get("text", "")
                            if t:
                                parts.append(t)
                    text = "\n".join(parts)

                if not text.strip():
                    continue

                if len(text) > MAX_CONTENT_CHARS:
                    text = text[:MAX_CONTENT_CHARS] + "..."

                messages.append({"role": role, "content": text})
    except Exception as e:
        print(f"  Warning: Could not read {transcript_path}: {e}", file=sys.stderr)
        return []

    return messages[-MAX_MESSAGES:]


def call_haiku(api_key, prompt_text):
    """Call Anthropic API with Haiku for categorization."""
    import http.client
    import ssl

    try:
        payload = json.dumps(
            {
                "model": MODEL,
                "max_tokens": 150,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt_text,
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
        response_text = ""
        for block in text_blocks:
            if block.get("type") == "text":
                response_text += block.get("text", "")

        return response_text.strip() if response_text.strip() else None

    except Exception as e:
        print(f"  API call failed: {e}", file=sys.stderr)
        return None


def parse_categorization(response_text):
    """Parse Haiku's JSON response, handling malformed output gracefully."""
    if not response_text:
        return None

    # Try to extract JSON from the response
    text = response_text.strip()

    # Sometimes Haiku wraps in markdown code blocks
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                text = part
                break

    # Find the JSON object
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end == 0:
        return None

    try:
        result = json.loads(text[start:end])
        project = result.get("project", "").strip()
        confidence = result.get("confidence", "low").strip()
        reason = result.get("reason", "").strip()

        if not project:
            return None

        return {
            "project": project,
            "confidence": confidence,
            "reason": reason,
        }
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------------------
# Categorization logic
# ---------------------------------------------------------------------------

CATEGORIZE_PROMPT_TEMPLATE = """Given this Amplifier AI session summary, determine which project this work relates to.

Known projects:
{project_list}

Rules:
- If the session clearly maps to ONE project, return that project slug exactly as listed above.
- If it spans multiple projects, return the PRIMARY one (where the most work happened).
- If it's general research, brainstorming, or personal task not tied to any specific project, return "general".
- If it's about a NEW project not in the list above, suggest a lowercase slug name.
- If it's a system maintenance task (killing processes, fixing VS Code, etc.), return "general".
- If it's about session repairs or rewinding, look at WHAT was being repaired — categorize by the underlying project.

Session summary:
{content}

Return ONLY a JSON object, no other text:
{{"project": "slug", "confidence": "high|medium|low", "reason": "one sentence"}}"""

CATEGORIZE_FROM_TRANSCRIPT_TEMPLATE = """Given this Amplifier AI session transcript, determine which project this work relates to.

Known projects:
{project_list}

Rules:
- If the session clearly maps to ONE project, return that project slug exactly as listed above.
- If it spans multiple projects, return the PRIMARY one (where the most work happened).
- If it's general research, brainstorming, or personal task not tied to any specific project, return "general".
- If it's about a NEW project not in the list above, suggest a lowercase slug name.
- If it's a system maintenance task (killing processes, fixing VS Code, etc.), return "general".

Transcript (last messages):
{content}

Return ONLY a JSON object, no other text:
{{"project": "slug", "confidence": "high|medium|low", "reason": "one sentence"}}"""


def categorize_session(api_key, record, project_list_str):
    """Categorize a single session. Returns categorization dict or None."""
    summary = record.get("summary", "")
    session_id = record.get("session_id", "")

    # Build content to send to Haiku
    if len(summary) > THIN_THRESHOLD:
        # Rich summary — use it directly (fast path)
        content = summary

        prompt = CATEGORIZE_PROMPT_TEMPLATE.format(
            project_list=project_list_str,
            content=content,
        )
    else:
        # Thin summary — need to read transcript
        transcript_path = find_transcript(session_id)
        if not transcript_path:
            return None

        messages = read_transcript_messages(transcript_path)
        if not messages:
            return None

        conversation_text = ""
        for msg in messages:
            role_label = "User" if msg["role"] == "user" else "Assistant"
            conversation_text += f"\n{role_label}: {msg['content']}\n"

        prompt = CATEGORIZE_FROM_TRANSCRIPT_TEMPLATE.format(
            project_list=project_list_str,
            content=conversation_text,
        )

    response = call_haiku(api_key, prompt)
    return parse_categorization(response)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Categorize uncategorized sessions in projector"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview categorization without moving anything",
    )
    parser.add_argument(
        "--source",
        type=str,
        default=None,
        help="Only process sessions from this source bucket (unknown, ANext, .)",
    )
    args = parser.parse_args()

    api_key = load_api_key()

    # Step 1: Build known project reference
    print("Loading known projects...")
    known_projects = load_known_projects()
    print(f"Found {len(known_projects)} known projects:\n")

    project_list_str = ""
    for slug, desc in sorted(known_projects.items()):
        line = f"  {slug}: {desc}"
        project_list_str += line + "\n"
        print(line)

    # Step 2: Load uncategorized sessions
    print("\nLoading uncategorized sessions...")
    sources = [args.source] if args.source else UNCATEGORIZED_SLUGS
    all_uncategorized = {}  # session_id -> (source_slug, record)

    for slug in sources:
        records = load_outcomes(slug)
        for sid, rec in records.items():
            all_uncategorized[sid] = (slug, rec)
        print(f"  {slug}: {len(records)} sessions")

    total = len(all_uncategorized)
    print(f"\nTotal uncategorized: {total}")

    if total == 0:
        print("Nothing to categorize!")
        return

    # Step 3: Categorize each session with Haiku
    print(f"\n{'=' * 60}")
    if args.dry_run:
        print("DRY RUN — categorizing but NOT moving files")
    else:
        print("CATEGORIZING AND RE-FILING")
    print(f"{'=' * 60}\n")

    results = []  # (session_id, source_slug, record, categorization)
    failed = 0
    transcript_reads = 0

    for i, (sid, (source_slug, rec)) in enumerate(
        sorted(
            all_uncategorized.items(),
            key=lambda x: x[1][1].get("timestamp", ""),
        )
    ):
        summary_preview = rec.get("summary", "")[:60]
        progress = f"[{i + 1}/{total}]"
        print(f"  {progress} {sid[:8]}... {summary_preview}", end="", flush=True)

        summary = rec.get("summary", "")
        if len(summary) <= THIN_THRESHOLD:
            transcript_reads += 1

        cat = categorize_session(api_key, rec, project_list_str)
        if not cat:
            print(" — FAILED")
            failed += 1
            continue

        project = cat["project"]
        confidence = cat["confidence"]

        results.append((sid, source_slug, rec, cat))
        print(f" -> {project} ({confidence})")

        # Small delay to avoid rate limiting
        time.sleep(0.05)

    # Step 4: Report
    print(f"\n{'=' * 60}")
    print("CATEGORIZATION RESULTS")
    print(f"{'=' * 60}")
    print(f"  Total processed:   {len(results)}")
    print(f"  Failed:            {failed}")
    print(f"  Transcript reads:  {transcript_reads} (thin summaries)")

    # Breakdown by target project
    by_target = {}
    new_projects = []
    general_sessions = []

    for sid, source_slug, rec, cat in results:
        target = cat["project"]
        by_target.setdefault(target, []).append((sid, source_slug, rec, cat))

        if target == "general":
            general_sessions.append((sid, rec, cat))
        elif target not in known_projects:
            new_projects.append((target, sid, rec, cat))

    print("\n  Breakdown by target project:")
    for target in sorted(by_target.keys()):
        count = len(by_target[target])
        confidence_counts = {}
        for _, _, _, cat in by_target[target]:
            c = cat["confidence"]
            confidence_counts[c] = confidence_counts.get(c, 0) + 1
        conf_str = ", ".join(f"{c}:{n}" for c, n in sorted(confidence_counts.items()))
        print(f"    {target}: {count} sessions ({conf_str})")

    if general_sessions:
        print(f"\n  Sessions staying as 'general' ({len(general_sessions)}):")
        for sid, rec, cat in general_sessions[:10]:
            print(f"    {sid[:8]}... {cat['reason'][:80]}")
        if len(general_sessions) > 10:
            print(f"    ... and {len(general_sessions) - 10} more")

    if new_projects:
        print("\n  New project suggestions:")
        seen = set()
        for target, sid, rec, cat in new_projects:
            if target not in seen:
                seen.add(target)
                print(f"    {target}: {cat['reason'][:80]}")

    if args.dry_run:
        print("\n  DRY RUN — no files changed. Run without --dry-run to apply.")
        return

    # Step 5: Re-file outcomes
    print(f"\n{'=' * 60}")
    print("RE-FILING OUTCOMES")
    print(f"{'=' * 60}")

    # Load all source outcomes (we'll remove from these)
    source_outcomes = {}
    for slug in UNCATEGORIZED_SLUGS:
        source_outcomes[slug] = load_outcomes(slug)

    # Load all target outcomes (we'll add to these)
    target_outcomes = {}
    projects_touched = set()

    for sid, source_slug, rec, cat in results:
        target = cat["project"]

        # Load target outcomes if not already loaded
        if target not in target_outcomes:
            target_outcomes[target] = load_outcomes(target)

        # Update the record with new project and categorization metadata
        updated_rec = dict(rec)
        updated_rec["project"] = target
        updated_rec["categorized_from"] = source_slug
        updated_rec["categorized_at"] = datetime.now(timezone.utc).isoformat()
        updated_rec["categorized_by"] = MODEL
        updated_rec["categorization_confidence"] = cat["confidence"]
        updated_rec["categorization_reason"] = cat["reason"]

        # Add to target
        target_outcomes[target][sid] = updated_rec
        projects_touched.add(target)

        # Remove from source
        if sid in source_outcomes.get(source_slug, {}):
            del source_outcomes[source_slug][sid]

    # Write updated source outcomes
    for slug in UNCATEGORIZED_SLUGS:
        if slug in source_outcomes:
            remaining = len(source_outcomes[slug])
            write_outcomes(slug, source_outcomes[slug])
            if remaining > 0:
                write_activity(slug, source_outcomes[slug])
            print(f"  {slug}: {remaining} sessions remaining")

    # Write updated target outcomes
    for target in sorted(projects_touched):
        write_outcomes(target, target_outcomes[target])
        write_activity(target, target_outcomes[target])
        print(f"  {target}: {len(target_outcomes[target])} total sessions")

    print(
        f"\n  Done! {len(results)} sessions re-filed to {len(projects_touched)} projects."
    )


if __name__ == "__main__":
    main()
