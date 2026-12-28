---
description: Install if needed and open the local Live Gantt chart
---

Find the running server for the current operating-system user before offering installation. Run the shared discovery command from the plugin root:

```sh
cd "${CLAUDE_PLUGIN_ROOT}" && python3 -B -m live_gantt.python_support live_gantt.open
```

On success it prints `Live Gantt: http://127.0.0.1:PORT`. Give the user that address to open in their browser; do not assume a fixed port. The command selects a supported Python before loading the application, verifies listener ownership and checks the page without requesting provider data. It can discover an existing current-user service on the original port without reinstalling it.

The command can fail in two ways:

- **It says the chart is not set up for this account yet.** This is normal on first use, not an error. Tell the user so in one sentence, describe setup as below and offer to do it.
- **It says no running server could be verified.** A copy is installed or running, but its ownership or readiness could not be confirmed. Report the diagnostic without claiming the server is absent, and never offer an unverified address. Offer to run the installer again, which refreshes and restarts an existing installation.

Describe setup in a few plain sentences covering these facts:

- It copies the application into a stable per-user data directory and starts it as a login service, using launchd on macOS or a systemd user service on Linux.
- It needs Python 3.11 or later, no administrator access and no other dependencies.
- The service reads local Claude Code and Codex session files to draw the chart and sends nothing off the computer. It serves only on this computer, on a port it chooses and remembers.
- It adds an optional `live-gantt-codex` command to `~/.local/bin` for monitoring isolated Codex terminal sessions.
- Newer plugin versions refresh the installed copy at session start.
- Once set up, the plugin reminds Claude to keep task estimates and progress current, and can hold a turn open for a stale plan at most once every five minutes. The Plan reminders option turns this off.

Discovery and provider sources remain separate for each operating-system user. Loopback is not user authentication.

Ask the user before running the installer. After approval, run:

```sh
"${CLAUDE_PLUGIN_ROOT}/scripts/install.sh"
```

Recheck the server with the first command and give the printed address. If installation or the recheck fails, report the error instead of claiming the chart is running. Do not override the port or change provider configuration to bypass a discovery failure.
