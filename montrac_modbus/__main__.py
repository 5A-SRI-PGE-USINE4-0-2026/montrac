"""CLI du démonstrateur : python -m montrac_modbus --help."""
import argparse
import asyncio
import logging
import math
import sys
import time

from .client import MontracClient
from .journal import JournalError
from .model import ModelConfig
from .protocol import (Acceptance, CommunicationError, Direction, Execution,
                       ProtocolError, UncertainCommand)
from .server import MockServer


def positive(value):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("Valeur finie strictement positive requise")
    return value


def parser():
    root = argparse.ArgumentParser(description="Montrac A1 — Modbus TCP local, sans ROS")
    commands = root.add_subparsers(dest="operation", required=True)
    for name in ("server", "state", "left", "right", "reconcile"):
        sub = commands.add_parser(name)
        sub.add_argument("--host", default="127.0.0.1")
        sub.add_argument("--port", type=int, default=15020)
        if name == "server":
            sub.add_argument("--state", default=".runtime/plc.sqlite3")
            sub.add_argument("--init-state", action="store_true")
            sub.add_argument("--initial", choices=("left", "right"), default="right")
            sub.add_argument("--movement", type=positive, default=0.5)
            sub.add_argument("--fault-timeout", type=positive, default=1.0)
            sub.add_argument("--fault", action="store_true")
            sub.add_argument("--disconnect", type=positive, default=0, metavar="SECONDS")
            sub.add_argument("--drop-commit-response", action="store_true")
            sub.add_argument("--trace", default=".runtime/trace.jsonl")
            sub.add_argument("--stats", default=".runtime/stats.json")
        else:
            sub.add_argument("--timeout", type=positive, default=0.5)
            sub.add_argument("--journal", default=".runtime/client.sqlite3")
            sub.add_argument("--init-journal", action="store_true")
            if name in ("left", "right"):
                sub.add_argument("--request-id")
                sub.add_argument("--reconnect", action="store_true", help="Réconcilier uniquement par lectures")
            if name != "state":
                sub.add_argument("--reconcile-timeout", type=positive, default=8.0)
    return root


def display(snapshot):
    print(f"Protocol version: {snapshot.protocol_version}")
    print(f"PLC epoch: {snapshot.boot_id}")
    print(f"Current switch position: {snapshot.positions[0].name}")
    print(f"Heartbeat: {snapshot.heartbeat}")
    print(f"Command status: id={snapshot.ack_id} {snapshot.acceptance.name}/{snapshot.execution.name}")


def reporter():
    accepted = False
    last = None
    def report(snapshot):
        nonlocal accepted, last
        if snapshot.acceptance == Acceptance.ACCEPTED and not accepted:
            print("Command acknowledged\nCommand accepted", flush=True)
            accepted = True
        if snapshot.execution != last:
            if snapshot.execution == Execution.RUNNING:
                print("Execution in progress", flush=True)
            elif snapshot.execution == Execution.DONE:
                print("Execution completed (simulated)", flush=True)
                print(f"Final switch position: {snapshot.positions[0].name}", flush=True)
            elif snapshot.execution in (Execution.REJECTED, Execution.FAILED):
                print(f"Execution {snapshot.execution.name}: {snapshot.command_error.name}", flush=True)
            last = snapshot.execution
    return report


def reconcile_until(client, timeout, progress):
    deadline = time.monotonic() + timeout
    pending = client.pending
    if not pending:
        snapshot = client.reconcile()
        display(snapshot)
        print("No unresolved command; no write sent")
        return snapshot
    command = pending["command"]
    while time.monotonic() < deadline:
        try:
            client.reconnect()
            snapshot = client.reconcile(timeout=min(2.0, max(.001, deadline - time.monotonic())))
            if snapshot.matches(command):
                progress(snapshot)
                if snapshot.execution.terminal:
                    print("Reconciled by reads only; no command replay")
                    return snapshot
        except (CommunicationError, ProtocolError):
            pass
        time.sleep(min(0.1, max(0, deadline - time.monotonic())))
    raise UncertainCommand("Résultat toujours incertain ; conserver le journal et ne pas rejouer")


def main(argv=None):
    args = parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING)
    try:
        if args.operation == "server":
            server = MockServer(
                host=args.host, port=args.port, state_path=args.state, initialize=args.init_state,
                config=ModelConfig(Direction[args.initial.upper()], args.movement, args.fault_timeout, args.fault),
                disconnect_s=args.disconnect, drop_commit_response=args.drop_commit_response,
                trace_path=args.trace, stats_path=args.stats,
            )
            asyncio.run(server.run())
            return 0
        with MontracClient(host=args.host, port=args.port, timeout=args.timeout,
                           journal_path=None if args.operation == "state" else args.journal,
                           initialize=args.init_journal) as client:
            print("Connected to mock PLC", flush=True)
            if args.operation == "state":
                display(client.synchronize())
                return 0
            progress = reporter()
            if args.operation == "reconcile":
                result = reconcile_until(client, args.reconcile_timeout, progress)
            else:
                display(client.synchronize())
                direction = Direction[args.operation.upper()]
                print(f"Command: A1 -> {direction.name}", flush=True)
                try:
                    command = client.submit(direction, request_id=args.request_id)
                    print(f"Command key: boot={command.boot_id}, id={command.command_id}", flush=True)
                    client.wait_ack(command, progress=progress)
                    result = client.wait_result(command, progress=progress)
                except UncertainCommand:
                    print("Result uncertain. No command replay.", flush=True)
                    if not args.reconnect:
                        raise
                    result = reconcile_until(client, args.reconcile_timeout, progress)
            return 0 if result.execution == Execution.DONE else 1
    except KeyboardInterrupt:
        return 0
    except (CommunicationError, ProtocolError, UncertainCommand, JournalError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
