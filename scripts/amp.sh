#!/usr/bin/env bash
# amp.sh — tmux-based project session management for Amplifier
# Source this file in your .bashrc: source ~/dev/ANext/amplifier-bundle-daily-flow/scripts/amp.sh

AMP_SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AMP_ANEXT="$HOME/dev/ANext"

amp() {
    local query="$1"

    # If no arg, infer from cwd
    if [ -z "$query" ]; then
        local cwd="$(pwd)"
        if [[ "$cwd" == "$AMP_ANEXT/"* ]]; then
            # Extract project name from path
            query="${cwd#$AMP_ANEXT/}"
            query="${query%%/*}"
        else
            echo "Not in a project directory. Usage: amp <project>"
            echo "Try: amp --list"
            return 1
        fi
    fi

    if [ "$query" = "--list" ] || [ "$query" = "-l" ]; then
        python3 "$AMP_SCRIPTS_DIR/amp-resolve.py" --list
        return
    fi

    # Resolve project name to directory
    local project_dir
    project_dir=$(python3 "$AMP_SCRIPTS_DIR/amp-resolve.py" "$query" 2>&1)
    local rc=$?
    if [ $rc -ne 0 ]; then
        echo "$project_dir"  # Error message from resolver
        return $rc
    fi

    # Derive session name from directory name
    local project_name=$(basename "$project_dir")
    local session_name="amp-${project_name}"

    if tmux has-session -t "$session_name" 2>/dev/null; then
        if [ -n "$TMUX" ]; then
            # Already in tmux — add a new window to the project session
            tmux new-window -t "$session_name" -c "$project_dir" -n "amp" "amplifier; exec bash"
            tmux switch-client -t "$session_name"
        else
            # Not in tmux — attach to existing session
            tmux attach -t "$session_name"
        fi
    else
        # Create new session
        if [ -n "$TMUX" ]; then
            # Inside tmux — create detached then switch
            tmux new-session -d -s "$session_name" -c "$project_dir" -n "amp" "amplifier; exec bash"
            tmux switch-client -t "$session_name"
        else
            # Outside tmux — create and attach
            tmux new-session -s "$session_name" -c "$project_dir" -n "amp" "amplifier; exec bash"
        fi
    fi
}

amp-ls() {
    local sessions
    sessions=$(tmux ls 2>/dev/null | grep "^amp-" || true)

    if [ -z "$sessions" ]; then
        echo "No active project sessions."
        echo "Start one with: amp <project>"
        echo "Projects: $(python3 "$AMP_SCRIPTS_DIR/amp-resolve.py" --list 2>/dev/null | cut -f1 | head -10 | tr '\n' ' ')"
        return
    fi

    echo "Active project sessions:"
    echo "─────────────────────────────────────"
    while IFS= read -r line; do
        local name=$(echo "$line" | cut -d: -f1)
        local info=$(echo "$line" | cut -d: -f2-)
        local short="${name#amp-}"
        printf "  %-25s %s\n" "$short" "$info"
    done <<< "$sessions"
    echo "─────────────────────────────────────"
    echo "Attach: tmux attach -t <session-name>"
    echo "Or:     amp <project>  (adds a window if session exists)"
}

amp-restore() {
    local sessions
    sessions=$(tmux ls 2>/dev/null | grep "^amp-" || true)

    if [ -z "$sessions" ]; then
        echo "No tmux sessions to restore."
        echo "Start fresh with: amp <project>"
        return
    fi

    echo "Surviving project sessions after crash:"
    echo "─────────────────────────────────────"
    local first=""
    while IFS= read -r line; do
        local name=$(echo "$line" | cut -d: -f1)
        local info=$(echo "$line" | cut -d: -f2-)
        [ -z "$first" ] && first="$name"
        printf "  %s %s\n" "$name" "$info"
    done <<< "$sessions"
    echo "─────────────────────────────────────"
    echo ""
    echo "Quick reattach:  tmux attach -t $first"
    echo "Or attach any:   tmux attach -t amp-<project>"
}

amp-kill() {
    local target="$1"
    if [ -z "$target" ]; then
        echo "Usage: amp-kill <project> | all"
        return 1
    fi

    if [ "$target" = "all" ]; then
        local sessions
        sessions=$(tmux ls 2>/dev/null | grep "^amp-" | cut -d: -f1 || true)
        if [ -z "$sessions" ]; then
            echo "No amp- sessions to kill."
            return
        fi
        while IFS= read -r name; do
            tmux kill-session -t "$name" 2>/dev/null && echo "Killed $name"
        done <<< "$sessions"
    else
        local session_name="amp-${target}"
        # Also try with amplifier- prefix
        if ! tmux has-session -t "$session_name" 2>/dev/null; then
            session_name="amp-amplifier-${target}"
        fi
        if tmux kill-session -t "$session_name" 2>/dev/null; then
            echo "Killed $session_name"
        else
            echo "No session: $session_name"
        fi
    fi
}

# Tab completion for amp
_amp_complete() {
    local cur="${COMP_WORDS[COMP_CWORD]}"
    local projects
    projects=$(python3 "$AMP_SCRIPTS_DIR/amp-resolve.py" --list 2>/dev/null | cut -f1 | sed 's/^amplifier-//')
    COMPREPLY=($(compgen -W "$projects" -- "$cur"))
}
complete -F _amp_complete amp
complete -F _amp_complete amp-kill
