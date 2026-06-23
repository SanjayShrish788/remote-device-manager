"""Wraps Firebase Admin SDK / Firestore access for the laptop agent."""

import logging
from typing import Optional

import firebase_admin
from firebase_admin import credentials, firestore
from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import GoogleAuthError

logger = logging.getLogger(__name__)

DEVICES_COLLECTION = "devices"
ACTIVITY_LOGS_SUBCOLLECTION = "activity_logs"


class FirebaseConnectionError(Exception):
    """Raised for any Firestore/auth failure - callers decide retry policy."""


class FirebaseService:
    def __init__(self, credentials_path: str) -> None:
        self._credentials_path = credentials_path
        self._app: Optional[firebase_admin.App] = None
        self._db = None

    def connect(self) -> None:
        """Idempotent: initializes the Firebase app and Firestore client once."""
        if self._app is not None:
            return

        logger.info("Connecting to Firebase...")
        try:
            cred = credentials.Certificate(self._credentials_path)
            self._app = firebase_admin.initialize_app(cred)
            self._db = firestore.client()
        except (FileNotFoundError, ValueError, GoogleAuthError) as exc:
            raise FirebaseConnectionError(f"Failed to initialize Firebase: {exc}") from exc

        logger.info("Firebase connection established.")

    def get_device_document(self, device_id: str) -> Optional[dict]:
        self.connect()
        try:
            snapshot = self._db.collection(DEVICES_COLLECTION).document(device_id).get()
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to read device document: {exc}") from exc

        if not snapshot.exists:
            return None
        return snapshot.to_dict()

    def acknowledge_command(self, device_id: str, command_id: str) -> None:
        self.connect()
        try:
            self._db.collection(DEVICES_COLLECTION).document(device_id).update(
                {"status": "acknowledged"}
            )
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to acknowledge command: {exc}") from exc

        logger.info(f"Acknowledged command {command_id}")

    def mark_executed(self, device_id: str, command_id: str) -> None:
        self.connect()
        try:
            self._db.collection(DEVICES_COLLECTION).document(device_id).update(
                {"status": "executed", "last_error": None}
            )
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to mark command executed: {exc}") from exc

        logger.info(f"Marked command {command_id} as executed")

    def mark_failed(self, device_id: str, command_id: str, error: str) -> None:
        self.connect()
        try:
            self._db.collection(DEVICES_COLLECTION).document(device_id).update(
                {"status": "failed", "last_error": error}
            )
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to mark command failed: {exc}") from exc

        logger.info(f"Marked command {command_id} as failed: {error}")

    def send_command(self, device_id: str, command: str, command_id: str) -> None:
        """Dev/testing helper: writes a pending command, simulating what the mobile app
        will do in later milestones. Not used by the agent's own poll loop."""
        self.connect()
        try:
            self._db.collection(DEVICES_COLLECTION).document(device_id).update(
                {"command": command, "command_id": command_id, "status": "pending"}
            )
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to send command: {exc}") from exc

    def log_activity(self, device_id: str, action: str, status: str,
                      details: Optional[str] = None) -> None:
        """Appends an entry to devices/{device_id}/activity_logs. Write-only from
        the app's perspective - Firestore rules forbid the client from writing
        here, so this history can only ever reflect what the agent actually did."""
        self.connect()
        try:
            self._db.collection(DEVICES_COLLECTION).document(device_id).collection(
                ACTIVITY_LOGS_SUBCOLLECTION
            ).add({
                "action": action,
                "status": status,
                "details": details,
                "timestamp": firestore.SERVER_TIMESTAMP,
            })
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to log activity: {exc}") from exc

    def update_status(self, device_id: str, metrics: dict) -> None:
        """Heartbeat + monitoring write, called once per poll cycle. `metrics` is
        whatever status_monitor.collect_metrics() returns (device_name, os_version,
        cpu_usage_percent, ram_usage_percent, battery_percentage)."""
        self.connect()
        try:
            self._db.collection(DEVICES_COLLECTION).document(device_id).update(
                {**metrics, "last_seen_online": firestore.SERVER_TIMESTAMP}
            )
        except GoogleAPICallError as exc:
            raise FirebaseConnectionError(f"Failed to update device status: {exc}") from exc
