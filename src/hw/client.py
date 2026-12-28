"""Talk to the root helper over its Unix socket."""

import json
import socket

SOCKET_PATH = "/run/acer-control-center/helper.sock"


class HelperError(RuntimeError):
    pass


def call(cmd, path=SOCKET_PATH, timeout=3.0, **params):
    """Send one command and return its data, or raise HelperError."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect(str(path))
            sock.sendall(json.dumps({"cmd": cmd, **params}).encode() + b"\n")
            with sock.makefile("rb") as stream:
                reply = json.loads(stream.readline())
    except (OSError, ValueError) as error:
        raise HelperError(f"helper not reachable: {error}") from error
    if not reply.get("ok"):
        raise HelperError(reply.get("error", "unknown error"))
    return reply.get("data")
