"""Run thv vmcp serve over two real backends and compare the instructions that real client SDKs receive.
Usage: check.py <thv> <python with mcp 1.x> <python with mcp 2.x> <folder with client.mjs and node_modules> <work folder>"""
import contextlib
import json
import os
import pathlib
import signal
import socket
import subprocess
import sys
import time

thv, python1, python2, node_dir, work = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4]), pathlib.Path(sys.argv[5])
here = pathlib.Path(__file__).resolve().parent
# thv gets a home of its own, so that it never reads or changes the state of the user.
env = os.environ | {"HOME": str(work), "NO_COLOR": "1", "TOOLHIVE_USAGE_METRICS_ENABLED": "false"} | {
    f"XDG_{k}_HOME": str(work / k.lower()) for k in ("CONFIG", "DATA", "STATE", "CACHE")}


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def running(name: str, port: int, *command: str):
    log = work / f"{name}.log"
    with log.open("w") as out:
        process = subprocess.Popen(command, stdout=out, stderr=subprocess.STDOUT, env=env, cwd=work)
    try:
        for _ in range(300):
            if process.poll() is not None:
                sys.exit(f"{name} stopped with {process.returncode}:\n{log.read_text()[-2000:]}")
            with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", port), 1):
                break
            time.sleep(0.1)
        else:
            sys.exit(f"{name} does not listen after 30 seconds:\n{log.read_text()[-2000:]}")
        yield log
    finally:
        process.send_signal(signal.SIGTERM)
        try:
            process.wait(15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def config(instructions: dict | None, ports: dict[str, int]) -> pathlib.Path:
    body = {
        "name": "verify", "groupRef": "verify", "incomingAuth": {"type": "anonymous"},
        "outgoingAuth": {"source": "inline", "default": {"type": "unauthenticated"}},
        "aggregation": {"conflictResolution": "prefix", "conflictResolutionConfig": {"prefixFormat": "{workload}_"}},
        "backends": [{"name": n, "url": f"http://127.0.0.1:{p}/mcp", "transport": "streamable-http"} for n, p in ports.items()],
    }
    if instructions is not None:
        body["instructions"] = instructions
    path = work / "vmcp.yaml"  # JSON is valid YAML
    path.write_text(json.dumps(body, indent=1))
    return path


def connect(url: str) -> list[dict]:
    clients = [subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=d) for c, d in (
        ([python2, str(here / "client.py"), url], work), (["node", "client.mjs", url], node_dir))]
    answers = []
    for client in clients:
        out, err = client.communicate(timeout=60)
        if client.returncode:
            sys.exit(f"a client failed:\n{err[-2000:]}")
        answers += [json.loads(line) for line in out.splitlines()]
    return answers


GIT, JIRA, VALUE = "[git]\nUse git.", "[jira]\nUse jira.", "Ask first."
CASES = [
    # name, instructions of the config, further flags, text that every client must receive
    ("forward and a value", {"value": VALUE, "forward": {}}, [], f"{GIT}\n\n{JIRA}\n\n{VALUE}"),
    ("prepend", {"value": VALUE, "mode": "prepend", "forward": {}}, [], f"{VALUE}\n\n{GIT}\n\n{JIRA}"),
    ("the cap leaves out jira", {"forward": {"maxLength": len(GIT)}}, [], GIT),
    ("forward with the optimizer", {"value": VALUE, "forward": {}}, ["--optimizer"], f"{GIT}\n\n{JIRA}\n\n{VALUE}"),
    ("forward not set", {"value": VALUE}, [], VALUE),
    ("instructions not set", None, [], None),
    ("jira does not answer", {"value": VALUE, "forward": {}}, [], f"{GIT}\n\n{VALUE}"),
]
failures = 0


def report(ok: bool, text: str) -> None:
    global failures
    failures += not ok
    print(("ok    " if ok else "WRONG ") + text, flush=True)


ports = {"git": free_port(), "jira": free_port()}
with (running("git", ports["git"], python1, str(here / "legacy_backend.py"), str(ports["git"])),
      running("jira", ports["jira"], python2, str(here / "modern_backend.py"), str(ports["jira"]))):
    for name, instructions, flags, want in CASES:
        used = ports | ({"jira": free_port()} if name == "jira does not answer" else {})
        port = free_port()
        with running("vmcp", port, thv, "vmcp", "serve", "--config", str(config(instructions, used)), "--port", str(port), *flags) as log:
            started = time.monotonic()
            answers = connect(f"http://127.0.0.1:{port}/mcp")
            seconds = time.monotonic() - started
        for a in answers:
            report(a["instructions"] == want, f"{name}: {a['client']} ({a['version']}, {len(a['tools'])} tools)"
                   + ("" if a["instructions"] == want else f": got {a['instructions']!r}, want {want!r}"))
        report(len(answers) == 4, f"{name}: {len(answers)} of 4 connections, {seconds:.1f} s")
        if "cap" in name:
            warnings = [line for line in log.read_text().splitlines() if "WARN" in line.upper() and "jira" in line and "nstructions" in line]
            report(len(warnings) == 1, f"{name}: {len(warnings)} warning that names jira")

rejected = {"replace with forward": {"value": VALUE, "mode": "replace", "forward": {}}, "neither value nor forward": {},
            "cap too large": {"forward": {"maxLength": 65537}}}
for name, instructions in rejected.items():
    for command in ("validate", "serve"):
        run = subprocess.run([thv, "vmcp", command, "--config", str(config(instructions, ports))], env=env, cwd=work,
                             capture_output=True, text=True, timeout=30)
        report(run.returncode != 0 and "nstructions" in run.stdout + run.stderr, f"{name}: vmcp {command} refuses the configuration")
print("wrong:", failures)
sys.exit(bool(failures))
