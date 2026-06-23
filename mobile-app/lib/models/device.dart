import 'package:cloud_firestore/cloud_firestore.dart';

/// Mirrors the `devices/{device_id}` Firestore document written/read by the
/// Python laptop agent. See docs/architecture.md in the repo root for the
/// full schema.
class Device {
  final String deviceId;
  final String? deviceName;
  final String? command;
  final String? commandId;
  final String status; // idle | pending | acknowledged | executed | failed
  final String? lastError;
  final DateTime? lastSeenOnline;
  final int? batteryPercentage; // null on desktops with no battery
  final String? ownerUid; // null until a user claims this device (Milestone 4)
  final String? osVersion;
  final int? cpuUsagePercent;
  final int? ramUsagePercent;

  Device({
    required this.deviceId,
    this.deviceName,
    this.command,
    this.commandId,
    required this.status,
    this.lastError,
    this.lastSeenOnline,
    this.batteryPercentage,
    this.ownerUid,
    this.osVersion,
    this.cpuUsagePercent,
    this.ramUsagePercent,
  });

  factory Device.fromFirestore(String id, Map<String, dynamic> data) {
    final lastSeenTimestamp = data['last_seen_online'];
    return Device(
      deviceId: id,
      deviceName: data['device_name'] as String?,
      command: data['command'] as String?,
      commandId: data['command_id'] as String?,
      status: data['status'] as String? ?? 'idle',
      lastError: data['last_error'] as String?,
      lastSeenOnline:
          lastSeenTimestamp is Timestamp ? lastSeenTimestamp.toDate() : null,
      batteryPercentage: (data['battery_percentage'] as num?)?.round(),
      ownerUid: data['owner_uid'] as String?,
      osVersion: data['os_version'] as String?,
      cpuUsagePercent: (data['cpu_usage_percent'] as num?)?.round(),
      ramUsagePercent: (data['ram_usage_percent'] as num?)?.round(),
    );
  }

  bool get isUnclaimed => ownerUid == null;
  bool isOwnedBy(String uid) => ownerUid == uid;

  /// The agent writes a last_seen_online heartbeat every poll cycle (5s by
  /// default); treat the device as online if we've heard from it recently.
  bool get isOnline {
    final seen = lastSeenOnline;
    if (seen == null) return false;
    return DateTime.now().difference(seen) < const Duration(seconds: 15);
  }

  bool get isCommandInFlight => status == 'pending' || status == 'acknowledged';
}
