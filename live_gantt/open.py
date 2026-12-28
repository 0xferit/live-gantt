"""Report the current account's verified chart address without reading session data."""

import os
import sys

from .endpoint import chart_in_use, discover_server_url

NOT_SET_UP = ("The Live Gantt chart is not set up for this account yet. "
              "Setup copies it into your user data directory and starts it at login; "
              "no administrator access is needed.")
UNVERIFIED = ("No running Live Gantt server could be verified for this account. "
              "Check its installation and service logs.")
SANDBOXED = ("Codex's sandbox hides local servers, so this command cannot tell whether Live Gantt is running. "
             "Ask the user to run it in their own terminal.")
SANDBOX_VARIABLE = "CODEX_SANDBOX_NETWORK_DISABLED"


def _diagnostic():
    if os.environ.get(SANDBOX_VARIABLE) == "1":
        return SANDBOXED
    return UNVERIFIED if chart_in_use() else NOT_SET_UP


def main():
    """Print a verified URL, or say whether the chart still needs setup or could not be verified."""
    address = discover_server_url()
    if address is None:
        print(_diagnostic(), file=sys.stderr)
        return 1
    print(f"Live Gantt: {address}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
