#!/bin/sh
# Print the current agent session: agent, id, transcript, resume command.
# Usage: find-session.sh [working-directory]
# Writes nothing. Exit 1 on a bad argument.

case "$1" in
  -h|--help)
    echo "usage: find-session.sh [working-directory]"
    echo "Prints key: value lines for the agent session running in that directory."
    echo "Reads \$CLAUDE_CODE_SESSION_ID first, then the local stores of"
    echo "Claude Code, Copilot, Codex and Cursor. Never writes."
    exit 0 ;;
esac

cwd="${1:-$PWD}"
if [ ! -d "$cwd" ]; then
  echo "find-session.sh: not a directory: $cwd" >&2
  exit 1
fi
cwd=$(cd "$cwd" && pwd)

# Claude Code: exact, from the environment.
if [ -n "$CLAUDE_CODE_SESSION_ID" ]; then
  id="$CLAUDE_CODE_SESSION_ID"
  encoded=$(printf '%s' "$cwd" | tr '/' '-')
  transcript="$HOME/.claude/projects/$encoded/$id.jsonl"
  if [ ! -f "$transcript" ]; then
    found=$(find "$HOME/.claude/projects" -name "$id.jsonl" 2>/dev/null | head -1)
    [ -n "$found" ] && transcript="$found"
  fi
  name=""; version=""; entry=""
  if [ -n "$CLAUDE_PID" ] && [ -f "$HOME/.claude/sessions/$CLAUDE_PID.json" ]; then
    meta="$HOME/.claude/sessions/$CLAUDE_PID.json"
    name=$(sed -n 's/.*"name":"\([^"]*\)".*/\1/p' "$meta")
    version=$(sed -n 's/.*"version":"\([^"]*\)".*/\1/p' "$meta")
    entry=$(sed -n 's/.*"entrypoint":"\([^"]*\)".*/\1/p' "$meta")
  fi
  echo "agent: Claude Code${version:+ $version}${entry:+ ($entry)}"
  echo "session_id: $id"
  [ -n "$name" ] && echo "session_name: $name"
  echo "transcript: $transcript"
  [ -f "$transcript" ] || echo "note: transcript file not found at that path"
  echo "resume: cd $cwd && claude --resume $id"
  echo "confidence: exact"
  exit 0
fi

# Copilot CLI: newest session for this cwd.
if [ -f "$HOME/.copilot/session-store.db" ] && command -v sqlite3 >/dev/null 2>&1; then
  row=$(sqlite3 -separator '|' "$HOME/.copilot/session-store.db" \
    "select id, updated_at from sessions where cwd = '$cwd' order by updated_at desc limit 1" 2>/dev/null)
  if [ -n "$row" ]; then
    id=${row%%|*}; when=${row#*|}
    client=$(sed -n 's/^client_name: *//p' "$HOME/.copilot/session-state/$id/workspace.yaml" 2>/dev/null)
    echo "agent: GitHub Copilot${client:+ ($client)}"
    echo "session_id: $id"
    echo "updated_at: $when"
    echo "transcript: $HOME/.copilot/session-state/$id/events.jsonl"
    echo "resume: cd $cwd && copilot --resume $id"
    echo "confidence: newest"
    exit 0
  fi
fi

# Codex CLI: newest rollout whose first line names this cwd.
if [ -d "$HOME/.codex/sessions" ]; then
  match=$(find "$HOME/.codex/sessions" -name 'rollout-*.jsonl' 2>/dev/null \
    | while read -r f; do
        if head -1 "$f" | grep -q "\"cwd\":\"$cwd\""; then
          echo "$(stat -f '%m' "$f" 2>/dev/null || stat -c '%Y' "$f") $f"
        fi
      done | sort -rn | head -1 | cut -d' ' -f2-)
  if [ -n "$match" ]; then
    id=$(basename "$match" .jsonl | sed 's/.*-\([0-9a-f-]\{36\}\)$/\1/')
    echo "agent: Codex"
    echo "session_id: $id"
    echo "transcript: $match"
    echo "resume: cd $cwd && codex resume $id"
    echo "confidence: newest"
    exit 0
  fi
fi

# Cursor agent CLI: newest store under the cwd's hash.
if [ -d "$HOME/.cursor/chats" ]; then
  hash=$(printf '%s' "$cwd" | md5 2>/dev/null || printf '%s' "$cwd" | md5sum | cut -d' ' -f1)
  if [ -d "$HOME/.cursor/chats/$hash" ]; then
    newest=$(ls -t "$HOME/.cursor/chats/$hash" 2>/dev/null | head -1)
    if [ -n "$newest" ]; then
      echo "agent: Cursor"
      echo "session_id: $newest"
      echo "transcript: $HOME/.cursor/chats/$hash/$newest/store.db"
      echo "resume: cd $cwd && agent --resume=$newest"
      echo "confidence: newest"
      exit 0
    fi
  fi
fi

echo "agent: unknown"
echo "note: no session found for $cwd; read references/agent-stores.md and look by hand"
echo "confidence: none"
exit 0
