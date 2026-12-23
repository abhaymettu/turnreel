"""Synthetic black-box test peer. This is never linked to Turnreel."""
import json
import os
import sys
import time

VERSION = "2025-11-25"
PUBLIC = "files.read:v1/agent-test_7"
TOOLS = [PUBLIC, "n" * 64, "b" * 65, "bad\x1b[2Jname"]
RESPONSE_MARKER = "response-private-14241"
STDERR_MARKER = "stderr-private-33561"
ERROR_MARKER = "error-private-42150"


def reply(message, mode):
    method = message["method"]
    if method == "notifications/initialized":
        assert "id" not in message
        return None
    response = {"jsonrpc": "2.0", "id": message["id"]}
    if method == "initialize":
        result = {"protocolVersion": VERSION, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "peer", "version": "1"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [{"name": name, "inputSchema": {"type": "object"}}
                            for name in TOOLS]}
    elif method == "tools/call":
        assert message["params"]["name"] in TOOLS
        if mode == "stall":
            # The observer waits for this after receiving the request. Do not
            # persist arguments or replies in the coordination file.
            with open(sys.argv[2], "xb") as signal:
                signal.write(b"received")
            time.sleep(15)
        if mode == "mismatch":
            response["id"] = str(message["id"])
        if mode == "rpc_error":
            return dict(response, error={"code": -32603, "message": ERROR_MARKER})
        result = {"content": [{"type": "text", "text": RESPONSE_MARKER}],
                  "isError": mode == "tool_error"}
    else:
        raise AssertionError("unexpected method")
    return dict(response, result=result)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"


if __name__ == "__main__":
    if "TURNREEL_TEST_PRIVATE" in os.environ:
        sys.exit(71)
    print(STDERR_MARKER, file=sys.stderr, flush=True)
    for line in sys.stdin.buffer:
        response = reply(json.loads(line), sys.argv[1])
        if response is not None:
            raw = encode(response)
            if sys.argv[1] == "split":
                sys.stdout.buffer.write(raw[:7])
                sys.stdout.buffer.flush()
                time.sleep(0.01)
                raw = raw[7:]
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()
