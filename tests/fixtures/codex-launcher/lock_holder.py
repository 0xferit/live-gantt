"""A descendant that ignores termination and holds a lock until its process group is killed."""

import fcntl
import os
import signal
import time

signal.signal(signal.SIGTERM, signal.SIG_IGN)
stream = open(os.environ["LAUNCHER_TEST_DESCENDANT"], "w")
fcntl.flock(stream, fcntl.LOCK_EX)
stream.write(str(os.getpid()))
stream.flush()
time.sleep(60)
