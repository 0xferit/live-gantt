"""A stand-in for the native Codex command: it records its calls and answers over a local socket."""

from base64 import b64encode
from hashlib import sha1
import json, os, pathlib, socket, struct, subprocess, sys, threading, time, tomllib

def record(kind, **data):
    with open(os.environ["LAUNCHER_TEST_TRACE"], "a") as stream:
        stream.write(json.dumps({"kind": kind, "pid": os.getpid(), **data}) + "\n")

args = sys.argv[1:]
record("process", args=args, executable=sys.argv[0], cwd=os.getcwd(), codex_home=os.environ.get("CODEX_HOME"))
if "--version" in args:
    print("codex-test 1")
    sys.exit(0)
if "app-server" not in args:
    if any(value.startswith("sandbox_workspace_write.writable_roots=") for value in args):
        print("Error: sandbox_workspace_write.writable_roots overrides are not supported with --remote", file=sys.stderr)
        sys.exit(2)
    endpoint = args[args.index("--remote") + 1].removeprefix("unix://")
    record("tui", endpoint=endpoint, exists=pathlib.Path(endpoint).is_socket())
    print("native terminal output", flush=True)
    if os.environ.get("LAUNCHER_TEST_WAIT"):
        time.sleep(60)
    sys.exit(23)
if os.environ.get("LAUNCHER_TEST_SERVER_EXIT"):
    print("private credential must not escape", file=sys.stderr, flush=True)
    sys.exit(8)
if os.environ.get("LAUNCHER_TEST_DESCENDANT"):
    subprocess.Popen([sys.executable, os.environ["LAUNCHER_TEST_LOCK_HOLDER"]])
    while not pathlib.Path(os.environ["LAUNCHER_TEST_DESCENDANT"]).exists():
        time.sleep(0.01)
config = {"approval_policy": "on-request", "sandbox_mode": "workspace-write"}
config.update(json.loads(os.environ.get("LAUNCHER_TEST_CONFIG", "{}")))
for index, value in enumerate(args):
    if value == "-c":
        config.update(tomllib.loads(args[index + 1]))
endpoint = args[args.index("--listen") + 1].removeprefix("unix://")
listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
listener.bind(endpoint)
os.chmod(endpoint, 0o600)
listener.listen()
record("server", endpoint=endpoint)

def read(connection, length):
    data = b""
    while len(data) < length:
        block = connection.recv(length - len(data))
        if not block:
            raise EOFError()
        data += block
    return data

def serve(connection):
    with connection:
        try:
            header = b""
            while not header.endswith(b"\r\n\r\n"):
                header += read(connection, 1)
            key = next(line.split(b":", 1)[1].strip() for line in header.split(b"\r\n")
                       if line.lower().startswith(b"sec-websocket-key:"))
            accept = b64encode(sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
            connection.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
                               b"Connection: Upgrade\r\nSec-WebSocket-Accept: " + accept + b"\r\n\r\n")
            while True:
                first, second = read(connection, 2)
                length = second & 127
                if length == 126:
                    length = struct.unpack("!H", read(connection, 2))[0]
                elif length == 127:
                    length = struct.unpack("!Q", read(connection, 8))[0]
                mask = read(connection, 4)
                body = read(connection, length)
                message = json.loads(bytes(value ^ mask[index % 4] for index, value in enumerate(body)))
                method = message["method"]
                record("request", method=method, params=message.get("params"))
                if "id" not in message:
                    continue
                if method == "initialize":
                    result = {"userAgent": "codex-test/1"}
                elif method == "config/read":
                    result = {"config": config, "layers": json.loads(os.environ.get("LAUNCHER_TEST_LAYERS", "[]"))}
                elif method == "configRequirements/read":
                    result = json.loads(os.environ.get("LAUNCHER_TEST_REQUIREMENTS", '{"requirements": null}'))
                else:
                    thread_id = ("abcdef12-1234-4123-8123-123456789abc" if method == "thread/fork"
                                 else message.get("params", {}).get("threadId", "12345678-1234-4123-8123-123456789abc"))
                    mode = {"read-only": "readOnly", "workspace-write": "workspaceWrite",
                            "danger-full-access": "dangerFullAccess"}[config["sandbox_mode"]]
                    cwd = os.environ.get("LAUNCHER_TEST_SAVED_CWD", os.getcwd())
                    sandbox = {"type": mode}
                    if mode == "readOnly":
                        sandbox["networkAccess"] = False
                    if mode == "workspaceWrite":
                        sandbox.update(writableRoots=[], networkAccess=False, excludeSlashTmp=False,
                                       excludeTmpdirEnvVar=False)
                    result = {"thread": {"id": thread_id, "cwd": cwd}, "cwd": cwd,
                              "approvalPolicy": config["approval_policy"], "approvalsReviewer": "user",
                              "sandbox": sandbox, "activePermissionProfile": None}
                    result.update(json.loads(os.environ.get("LAUNCHER_TEST_POLICY", "{}")))
                payload = json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}).encode()
                prefix = b"\x81" + (bytes([len(payload)]) if len(payload) < 126
                                     else b"\x7e" + struct.pack("!H", len(payload)))
                connection.sendall(prefix + payload)
        except (EOFError, OSError):
            return

while True:
    connection, _ = listener.accept()
    threading.Thread(target=serve, args=(connection,), daemon=True).start()
