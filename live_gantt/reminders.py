"""Decide whether hooks may remind the session about its plan."""

from .endpoint import chart_in_use

REMINDERS_VARIABLE = "CLAUDE_PLUGIN_OPTION_REMINDERS"
REMINDERS_OFF = "false"


def reminders_wanted(environ):
    """Return True once the chart is in use, unless the plugin's reminders option is off.

    Claude Code exports the option only after the user has set it, so its absence means on.
    """
    return environ.get(REMINDERS_VARIABLE, "").strip().lower() != REMINDERS_OFF and chart_in_use()
