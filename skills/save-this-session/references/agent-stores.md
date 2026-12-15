# Where each agent keeps its sessions

Read this the first time you use `save-this-session` in a session, and whenever `scripts/find-session.sh` cannot identify the session. All paths are on the user's machine, under their home directory. Everything marked "verified" was checked against a real install. Everything marked "check first" comes from the agent's own documentation and has not been checked on this machine; confirm the path exists before you write it into a note.

## Which agent am I?

Look at the environment first. It is the only source that is exact.

| Signal | Agent |
|---|---|
| `CLAUDE_CODE_SESSION_ID` or `CLAUDECODE` is set | Claude Code |
| `COPILOT_*` variables, or the shell was started by `copilot` | Copilot CLI |
| `CODEX_*` variables, or `codex` is the parent process | Codex |
| `CURSOR_*` variables, or `cursor-agent` / `agent` is the parent | Cursor |

If nothing is set, look at which stores exist and which has the newest session for the working directory. That gives `confidence: newest`, not `exact`.

## Claude Code (verified)

- **Session id.** `$CLAUDE_CODE_SESSION_ID` in any shell the agent runs. Also in `~/.claude/sessions/<pid>.json` where `<pid>` is `$CLAUDE_PID`; that file has `sessionId`, `cwd`, `version`, `entrypoint` (`claude-vscode`, `claude-desktop`, or the terminal) and the session's `name`.
- **Transcript.** `~/.claude/projects/<encoded cwd>/<session id>.jsonl`. The encoded cwd is the absolute path with every `/` replaced by `-`, so `/Users/you/project` becomes `-Users-you-project`. The first lines of the file carry `"sessionId"`.
- **Resume, terminal.** From the same directory:
  ```bash
  claude --resume <session id>
  ```
  `claude --resume` with no id opens a picker. `claude --continue` reopens the most recent session for the directory.
- **Resume, VS Code or desktop app.** The session shows in the app's session list under its name. The CLI command above also works and opens the same transcript.

## GitHub Copilot CLI (verified store, resume command from docs)

- **Store.** `~/.copilot/session-store.db`, SQLite. The `sessions` table has `id`, `cwd`, `branch`, `summary`, `updated_at`. One folder per session under `~/.copilot/session-state/<session id>/` with `workspace.yaml` (`id`, `cwd`, `client_name`, `name`, `created_at`) and `events.jsonl`.
- **Session id.** Copilot does not export it to the shell. Take the newest row for this `cwd`:
  ```bash
  sqlite3 ~/.copilot/session-store.db \
    "select id, updated_at, summary from sessions where cwd = '$PWD' order by updated_at desc limit 3"
  ```
  Or, without sqlite3, the newest `workspace.yaml` whose `cwd` matches. This is `confidence: newest`.
- **Resume, terminal.**
  ```bash
  copilot --resume <session id>
  ```
  `copilot --continue` reopens the most recent one.
- **Resume, VS Code.** When `client_name` is `vscode-agent-host`, the session was in the VS Code chat view. Reopen it from the chat history there. The CLI command may still load it; say "unconfirmed" in the note if you did not try.

## Codex CLI (check first)

- **Store.** `~/.codex/sessions/<YYYY>/<MM>/<DD>/rollout-<timestamp>-<session id>.jsonl`. The first line is a `session_meta` record with `id` and `cwd`.
- **Session id.** The UUID at the end of the newest rollout filename whose `cwd` matches. `confidence: newest`.
- **Resume.**
  ```bash
  codex resume <session id>
  ```
  `codex resume --last` reopens the most recent one. `codex resume` with no argument opens a picker.

## Cursor (check first)

- **Agent CLI.** Sessions list with `agent ls`. Resume with:
  ```bash
  agent --resume=<chat id>
  ```
  `agent resume` reopens the most recent one.
- **Store.** `~/.cursor/chats/<workspace hash>/<chat id>/store.db`. The workspace hash is the MD5 of the absolute working directory path.
- **IDE chats.** Chats from the Cursor editor itself live in `~/Library/Application Support/Cursor/User/workspaceStorage/<hash>/state.vscdb` on macOS and are reopened from the editor's chat history, not from a command. If that is what the user had, say so and give the workspace folder instead of a command.

## When the id is not certain

Write the id you found, set the confidence row to `newest`, and in the reply say what to check: open the resume command and look at the first message. If it is not this session, the next newest row for the same directory is it.
