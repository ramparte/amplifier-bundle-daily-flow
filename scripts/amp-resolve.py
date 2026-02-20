#!/usr/bin/env python3
"""Resolve a fuzzy project name to a directory.

Usage: amp-resolve.py distro  → /home/samschillace/dev/ANext/amplifier-distro
       amp-resolve.py tui     → /home/samschillace/dev/ANext/amplifier-tui
       amp-resolve.py stories → /home/samschillace/dev/ANext/amplifier-stories
       amp-resolve.py --list  → list all known projects
"""

import sys
from pathlib import Path

ANEXT = Path.home() / "dev" / "ANext"
PROJECTOR = Path.home() / ".amplifier" / "projector" / "projects"


def get_projects():
    """Get all known projects from projector + filesystem."""
    projects = {}

    # From projector
    if PROJECTOR.exists():
        for d in PROJECTOR.iterdir():
            if d.is_dir() and (d / "project.yaml").exists():
                projects[d.name] = None  # will resolve dir below

    # From filesystem
    if ANEXT.exists():
        for d in sorted(ANEXT.iterdir()):
            if d.is_dir() and not d.name.startswith(".") and d.name != "Inactive":
                slug = d.name
                projects[slug] = str(d)

    return projects


def resolve(query):
    """Resolve a fuzzy query to a project directory."""
    query = query.lower().strip()
    projects = get_projects()

    # Exact match
    if query in projects and projects[query]:
        return projects[query]

    # With amplifier- prefix
    prefixed = f"amplifier-{query}"
    if prefixed in projects and projects[prefixed]:
        return projects[prefixed]

    # Substring match
    matches = []
    for name, path in projects.items():
        if path and query in name.lower():
            matches.append((name, path))

    if len(matches) == 1:
        return matches[0][1]
    elif len(matches) > 1:
        # Return all matches as error
        print(
            f"Ambiguous: {query} matches: {', '.join(m[0] for m in matches)}",
            file=sys.stderr,
        )
        sys.exit(2)

    # Abbreviation match (first letters)
    for name, path in projects.items():
        if path:
            parts = name.replace("amplifier-", "").split("-")
            abbrev = "".join(p[0] for p in parts if p)
            if query == abbrev:
                return path

    # No match
    print(f"Unknown project: {query}", file=sys.stderr)
    known = sorted(n for n, p in projects.items() if p)
    print(f"Known projects: {', '.join(known)}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: amp-resolve.py <project-name> | --list", file=sys.stderr)
        sys.exit(1)

    if sys.argv[1] == "--list":
        for name, path in sorted(get_projects().items()):
            if path:
                print(f"{name}\t{path}")
    else:
        print(resolve(sys.argv[1]))
