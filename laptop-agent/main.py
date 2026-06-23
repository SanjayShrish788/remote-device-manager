"""Entry point for the laptop agent.

Connects to Firestore, polls every N seconds for a pending command on this
device's document, validates it, and executes it (shutdown/restart/sleep/lock).
"""

import logging
import logging.handlers
import os
import sys
import time

import status_monitor
import system_actions
from command_handler import CommandHandler
from config.config import ConfigError, load_config
from firebase_service import FirebaseConnectionError, FirebaseService

logger = logging.getLogger(__name__)

MAX_BACKOFF_SECONDS = 60


def setup_logging(log_level: str) -> None:
    root = logging.getLogger()
    root.setLevel(log_level)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)
    root.addHandler(console_handler)

    try:
        log_dir = os.path.join(os.path.dirname(__file__), "logs")
        os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            os.path.join(log_dir, "agent.log"), maxBytes=1_000_000, backupCount=3
        )
        file_handler.setFormatter(fmt)
        root.addHandler(file_handler)
    except OSError as exc:
        root.warning(f"Could not set up file logging, continuing with console only: {exc}")


def _handle_command(firebase_service: FirebaseService, device_id: str, command: str,
                     command_id: str) -> None:
    logger.info(f"Received: {command}")

    if not system_actions.validate_command(command):
        logger.error(f"Rejected invalid command: {command}")
        firebase_service.mark_failed(device_id, command_id, f"Invalid command: {command}")
        firebase_service.log_activity(device_id, command, "failed", f"Invalid command: {command}")
        return

    firebase_service.acknowledge_command(device_id, command_id)
    logger.info(f"Executing {command} command...")

    try:
        system_actions.execute_command(command)
        logger.info("Command executed successfully.")
        firebase_service.mark_executed(device_id, command_id)
        firebase_service.log_activity(device_id, command, "executed")
    except system_actions.CommandExecutionError as exc:
        logger.error(f"Command execution failed: {exc}")
        firebase_service.mark_failed(device_id, command_id, str(exc))
        firebase_service.log_activity(device_id, command, "failed", str(exc))


def poll_loop(firebase_service: FirebaseService, handler: CommandHandler, device_id: str,
              poll_interval_seconds: int) -> None:
    consecutive_errors = 0

    while True:
        try:
            doc = firebase_service.get_device_document(device_id)
            new_command = handler.check_for_new_command(doc)

            if new_command is None:
                logger.info("Listening...")
            else:
                _handle_command(firebase_service, device_id, new_command["command"],
                                 new_command["command_id"])

            firebase_service.update_status(device_id, status_monitor.collect_metrics())

            consecutive_errors = 0
            time.sleep(poll_interval_seconds)

        except FirebaseConnectionError as exc:
            consecutive_errors += 1
            backoff = min(poll_interval_seconds * (2 ** consecutive_errors), MAX_BACKOFF_SECONDS)
            logger.error(f"Firestore error: {exc}. Retrying in {backoff}s...")
            time.sleep(backoff)

        except Exception as exc:  # noqa: BLE001 - background agent must never crash
            logger.error(f"Unexpected error in poll loop: {exc}", exc_info=True)
            time.sleep(poll_interval_seconds)


def main() -> None:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"[FATAL] Configuration error: {exc}", file=sys.stderr)
        sys.exit(1)

    setup_logging(config.log_level)
    logger.info(f"Starting laptop agent for device '{config.device_id}'")

    firebase_service = FirebaseService(config.firebase_credentials_path)
    handler = CommandHandler()

    poll_loop(firebase_service, handler, config.device_id, config.poll_interval_seconds)


if __name__ == "__main__":
    main()
