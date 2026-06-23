"""Executes validated Windows system actions: shutdown, restart, sleep, lock.

Only command_handler-detected, allow-listed commands ever reach _run()/ctypes calls
here - callers must check validate_command() before calling execute_command().
"""

import ctypes
import logging
import subprocess

logger = logging.getLogger(__name__)

VALID_COMMANDS = {"shutdown", "restart", "sleep", "lock"}

# Seconds of delay before shutdown/restart actually happens. Gives a window to
# cancel an accidental/erroneous trigger by running `shutdown /a` locally.
SHUTDOWN_DELAY_SECONDS = 10


class CommandExecutionError(Exception):
    """Raised when a validated system action fails to execute."""


def validate_command(command: str) -> bool:
    return command in VALID_COMMANDS


def execute_command(command: str) -> None:
    if command == "shutdown":
        _shutdown()
    elif command == "restart":
        _restart()
    elif command == "sleep":
        _sleep()
    elif command == "lock":
        _lock()
    else:
        # Should be unreachable - callers must call validate_command() first.
        raise CommandExecutionError(f"Unknown command: {command}")


def _run(args: list) -> None:
    try:
        subprocess.run(args, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or "").strip()
        raise CommandExecutionError(
            f"'{' '.join(args)}' failed (exit {exc.returncode}): {stderr}"
        ) from exc
    except OSError as exc:
        raise CommandExecutionError(f"'{' '.join(args)}' could not be started: {exc}") from exc


def _shutdown() -> None:
    _run(["shutdown", "/s", "/t", str(SHUTDOWN_DELAY_SECONDS), "/c", "Remote shutdown requested"])


def _restart() -> None:
    _run(["shutdown", "/r", "/t", str(SHUTDOWN_DELAY_SECONDS), "/c", "Remote restart requested"])


def _sleep() -> None:
    try:
        # SetSuspendState(bHibernate, bForce, bWakeupEventsDisabled)
        result = ctypes.windll.powrprof.SetSuspendState(False, True, False)
    except (AttributeError, OSError) as exc:
        raise CommandExecutionError(f"Sleep failed: {exc}") from exc
    if not result:
        raise CommandExecutionError("Sleep failed: SetSuspendState reported failure")


def _lock() -> None:
    try:
        result = ctypes.windll.user32.LockWorkStation()
    except (AttributeError, OSError) as exc:
        raise CommandExecutionError(f"Lock failed: {exc}") from exc
    if not result:
        raise CommandExecutionError("Lock failed: LockWorkStation reported failure")
