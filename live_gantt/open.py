"""Report the current account's verified chart address without reading session data."""

import sys

from .endpoint import chart_in_use, discover_server_url

NOT_SET_UP = ("The Live Gantt chart is not set up for this account yet. "
              "Setup copies it into your user data directory and starts it at login; "
              "no administrator access is needed.")
UNVERIFIED = ("No running Live Gantt server could be verified for this account. "
              "Check its installation and service logs.")


def main():
    """Print a verified URL, or say whether the chart still needs setup or could not be verified."""
    address = discover_server_url()
    if address is None:
        print(UNVERIFIED if chart_in_use() else NOT_SET_UP, file=sys.stderr)
        return 1
    print(f"Live Gantt: {address}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
