import 'package:cloud_firestore/cloud_firestore.dart';

/// Mirrors a document in `devices/{device_id}/activity_logs`, written only by
/// the laptop agent (Admin SDK) - the app can read but never write these.
class ActivityLog {
  final String id;
  final String action; // "shutdown" | "restart" | "sleep" | "lock" | ...
  final String status; // "executed" | "failed"
  final String? details;
  final DateTime? timestamp;

  ActivityLog({
    required this.id,
    required this.action,
    required this.status,
    this.details,
    this.timestamp,
  });

  factory ActivityLog.fromFirestore(String id, Map<String, dynamic> data) {
    final ts = data['timestamp'];
    return ActivityLog(
      id: id,
      action: data['action'] as String? ?? 'unknown',
      status: data['status'] as String? ?? 'unknown',
      details: data['details'] as String?,
      timestamp: ts is Timestamp ? ts.toDate() : null,
    );
  }

  bool get succeeded => status == 'executed';
}
