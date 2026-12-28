<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-on-dark.svg">
  <img src="docs/logo-on-light.svg" alt="Live Gantt, from Ferit's Bench and Wrench" height="72">
</picture>

# Live Gantt

Live Gantt turns the plan in a Claude Code or Codex session into a live timeline in your browser. You can see what is running, what is waiting on what, which agents are working, and when each milestone is likely to finish. It reads files already on your computer and sends nothing anywhere.

![Live Gantt showing a session with nine tasks in three lanes, expected finish times and account usage](docs/live-gantt.png)

*The chart, drawn from invented data.*

- **A forecast, not only a status.** Each milestone gets an expected finish and a later estimate, worked out from the estimates and dependencies in the plan.
- **Agents and long-running commands** appear under the task they belong to, so a silent one stands out.
- **An honest plan.** Missing estimates, stale progress and lost connections are shown as such, never filled in.
- **Account usage** for Codex, and for Claude Code if you opt in, with reset times and current pace.

## Install

You need macOS or Linux and Python 3.11 or later. There is nothing else to install or build. One chart shows sessions from both Claude Code and Codex, so set it up once, from either.

### Claude Code

If you added Live Gantt from the plugin directory, skip to the restart. Otherwise run:

```sh
claude plugin marketplace add 0xferit/live-gantt
claude plugin install live-gantt@live-gantt
```

Restart Claude Code, then enter:

```text
/live-gantt:open
```

### Codex

```sh
codex plugin marketplace add 0xferit/live-gantt
codex plugin add live-gantt@live-gantt
```

Start a new Codex session, then enter:

```text
$live-gantt:open
```

Codex gives you the setup command to run in a terminal. It prints the chart's address when it finishes. If you have already set up the chart, the command shows its address. Codex may also ask you to review the plugin's hooks; you can do that in `/hooks`. Trusting them lets each session show the chart's address and keep the installed copy up to date.

### What setup does

The first time, the assistant explains setup. Claude Code asks before going ahead; Codex leaves running the installer to you. Setup copies the application into your user data directory, starts it as a login service, and adds an optional `live-gantt-codex` command to `~/.local/bin`. It needs no administrator access. After that, the same command gives you the address of your chart.

Installing the plugin alone does not start the service or show any reminders. For updates, other ways to install and what setup writes, see [Installation](docs/reference.md#installation).

## Try it

These work the same in both. Only the command that opens the chart is spelled differently.

1. **Open the chart.** Enter `/live-gantt:open` in Claude Code or `$live-gantt:open` in Codex, and open the address you get.
2. **Plan work you can follow.** "Plan the CSV export with Live Gantt, in an Implementation lane and a Documentation lane, with estimates, then start." The chart forecasts when the milestone finishes.
3. **Track a long-running process.** "Run the full integration suite in the background and attach it to the current task." The chart shows whether the run is live, silent or finished.

The included skill teaches the assistant which details to record. Claude Code keeps them in its task list. Codex has no such list, so there the skill publishes the plan with a small command whose output stays in the session's own transcript. There is no separate plan file to maintain.

## Reminders

A chart is only useful if the plan behind it is current. Both assistants are told when a task lacks an estimate or a lane, when progress is missing, or when a finished run was never closed. How they hear about it differs:

- **Claude Code:** once the chart is set up, the plugin reminds Claude as it works. When Claude tries to end its turn with a stale plan, the plugin holds the turn open and asks for the fix, at most once every five minutes. To turn this off, set **Plan reminders** to false for Live Gantt in `/config`, or in the plugin's options under `/plugin`.
- **Codex:** the plan command lists what is missing each time Codex publishes the plan. It never holds a turn open.

The chart marks a stale plan in either case. See [the exact rules](docs/reference.md#freshness).

## Privacy

Live Gantt reads your local session transcripts and task files so it can draw them. Those files contain your conversations; the chart shows session titles, first prompts, project paths, task text and agent activity taken from them. Everything stays on your computer: nothing is sent to the author, Anthropic or anyone else, and Live Gantt does not copy transcripts or build a profile from them.

It keeps only these records of its own, until you delete them:

| Record | Contents | Limit |
| --- | --- | --- |
| Reminder state, in the plugin data directory | When each session was last reminded | One small file per session |
| Quota history, only if you opt in | Quota percentages, reset and observation times, session identifier | 512 records, one mebibyte |
| Service files, in the application directory | The copied application, source locations, saved port and process identity | Replaced on update or restart |
| Service logs | Requests to the local page and errors | Kept by launchd or systemd |
| Browser local storage | View choices and past milestone forecasts | Cleared with the browser's site data |

The page is served only on your own machine, at `127.0.0.1`. There are no analytics, remote assets or outbound requests, and Live Gantt never extracts credentials or changes your Claude Code or Codex settings. The optional `live-gantt-codex` command starts your own Codex, which connects to its provider as usual.

The local address is not password protected: another account on the same computer that can reach the port could open the chart. See [the full data boundaries](docs/reference.md#data-boundaries).

## Compatibility

Live Gantt works with Claude Code and with local Codex desktop and command-line sessions on macOS and Linux. Claude web chats, ordinary ChatGPT conversations and Cowork are not included.

- The Claude Code reader is tested with version **2.1.292**. The Codex reader is tested with the Codex command line, version **0.180.0**. The files they read are not a public interface, so an update to either can break parts of the chart until Live Gantt catches up.
- Codex's built-in plan tool is off by default and holds no estimates. For a forecast, ask Codex to plan with Live Gantt.
- On Linux, the chart cannot confirm that a session's process is still running, so its status can read **Unable to verify** while everything else works.
- Finish times are planning estimates, not promises. They are as good as the estimates in the task list.

If something is missing after an update, [open an issue](https://github.com/0xferit/live-gantt/issues) with your version and any warning text. Please do not attach private transcripts.

## Uninstall

Removing the plugin does not remove the login service. To remove the service first, ask Claude or Codex to run Live Gantt's `scripts/uninstall.sh` from the plugin directory, or run it yourself from a checkout:

```sh
./scripts/uninstall.sh
```

Then remove the plugin: from `/plugin` in Claude Code, or with `codex plugin remove live-gantt@live-gantt` in Codex. Logs, reminder state and quota history are kept; [the reference](docs/reference.md#uninstalling) says where they are.

## More

- [Reference](docs/reference.md): reading the chart, account usage, Codex monitoring, the local API and tests
- [Architecture](ARCHITECTURE.md): how sources, forecasts and the service fit together
- [Task planning skill](skills/live-gantt/SKILL.md): the plan details your assistant records

## Licence

Licensed under either of [Apache License, Version 2.0](LICENSE-APACHE) or [MIT licence](LICENSE-MIT) at your option.

Made by Ferit, as part of [Ferit's Bench and Wrench](https://bench-and-wrench.0xferit.workers.dev/)
