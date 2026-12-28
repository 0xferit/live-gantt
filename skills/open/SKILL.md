---
name: open
description: Open the user's local Live Gantt chart, or set it up first. Use when the user asks to open, find, show, install or set up Live Gantt or its timeline.
---

# Open Live Gantt

Find this account's running chart before offering setup. In Codex, the user runs the commands instead of you.

## Before you run anything

The commands below start in the plugin root, the folder two levels above this file. Claude Code has already filled in that path. If a command still shows a variable instead of a path, as in Codex, replace the whole variable, quotes included, with the plugin root's quoted absolute path. Do not run it with the variable: Codex does not set it for commands.

In Codex, if the session context already gives Live Gantt's address, give the user that address and stop. Otherwise do not run the commands yourself: Codex's sandbox blocks the local connection the first one checks and the folders the installer writes. Stay inside the sandbox, give the user the finished command with the real path, and ask them to run it in their own terminal.

## Find the chart

```sh
cd "${CLAUDE_PLUGIN_ROOT}" && python3 -B -m live_gantt.python_support live_gantt.open
```

On success it prints `Live Gantt: http://127.0.0.1:PORT`. Give the user that address to open in their browser; do not assume a fixed port. The command selects a supported Python, verifies who owns the server and checks the page without requesting session data.

It can fail in three ways:

- **It says the chart is not set up for this account yet.** This is normal on first use, not an error. Tell the user so in one sentence, describe setup as below and offer to do it.
- **It says Codex's sandbox hides local servers.** Give the user the command to run in their own terminal.
- **It says no running server could be verified.** A copy is installed or running, but its ownership or readiness could not be confirmed. Report the diagnostic without claiming the server is absent, and never offer an unverified address. Offer to run the installer again, which refreshes and restarts an existing installation.

## Set it up

Describe setup in a few plain sentences covering these facts:

- It copies the application into a stable per-user data directory and starts it as a login service, using launchd on macOS or a systemd user service on Linux.
- It needs Python 3.11 or later, no administrator access and no other dependencies.
- One chart shows both Claude Code and Codex sessions. The service reads their local session files and sends nothing off the computer. It serves only on this computer, on a port it chooses and remembers.
- It adds an optional `live-gantt-codex` command to `~/.local/bin` for monitoring isolated Codex terminal sessions.
- A newer plugin version refreshes the installed copy at session start. In Codex this needs the plugin's hooks to be trusted; otherwise ask to set up Live Gantt again after an update.
- In Claude Code, the plugin then reminds Claude to keep task estimates and progress current, and can hold a turn open for a stale plan at most once every five minutes. The Plan reminders option turns this off.

In Claude Code, ask the user before running the installer, and run it after approval. In Codex, give the user this command to run in their own terminal. It prints the chart's address when it finishes.

```sh
"${CLAUDE_PLUGIN_ROOT}/scripts/install.sh"
```

In Claude Code, find the chart again with the first command and give the printed address. If installation or the check fails, report the error instead of claiming the chart is running. Do not override the port or change provider configuration to bypass a failure.

Discovery and session sources remain separate for each operating-system user. The local address is not password protected.
