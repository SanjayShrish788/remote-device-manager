import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:uuid/uuid.dart';

import '../models/activity_log.dart';
import '../models/device.dart';

class FirestoreService {
  static const String _devicesCollection = 'devices';

  final FirebaseFirestore _db = FirebaseFirestore.instance;
  final Uuid _uuid = const Uuid();

  /// Live stream of a device's document. Emits null if the document doesn't
  /// exist yet (e.g. before the laptop agent has ever run).
  Stream<Device?> watchDevice(String deviceId) {
    return _db.collection(_devicesCollection).doc(deviceId).snapshots().map(
      (snapshot) {
        final data = snapshot.data();
        if (data == null) return null;
        return Device.fromFirestore(snapshot.id, data);
      },
    );
  }

  /// Writes a new pending command with a fresh command_id, mirroring what
  /// the laptop agent's command_handler.py expects to detect a "new" command.
  /// Returns the generated command_id.
  Future<String> sendCommand(String deviceId, String command) async {
    final commandId = _uuid.v4();
    await _db.collection(_devicesCollection).doc(deviceId).set({
      'command': command,
      'command_id': commandId,
      'status': 'pending',
    }, SetOptions(merge: true));
    return commandId;
  }

  /// Claims an unclaimed device for the given user. Only succeeds (per
  /// Firestore security rules) if the device's owner_uid is currently unset -
  /// the rules, not this client code, are what actually prevent a device from
  /// being re-claimed out from under its existing owner.
  Future<void> claimDevice(String deviceId, String uid) async {
    await _db.collection(_devicesCollection).doc(deviceId).set({
      'owner_uid': uid,
    }, SetOptions(merge: true));
  }

  /// Live stream of the device's most recent activity, newest first. Written
  /// only by the laptop agent - the client has no write path to this data per
  /// Firestore rules, so what's shown here is a trustworthy history.
  Stream<List<ActivityLog>> watchActivityLogs(String deviceId, {int limit = 50}) {
    return _db
        .collection(_devicesCollection)
        .doc(deviceId)
        .collection('activity_logs')
        .orderBy('timestamp', descending: true)
        .limit(limit)
        .snapshots()
        .map((snapshot) => snapshot.docs
            .map((doc) => ActivityLog.fromFirestore(doc.id, doc.data()))
            .toList());
  }
}
