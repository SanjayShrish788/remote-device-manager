import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/material.dart';

import '../models/device.dart';
import '../services/app_config.dart';
import '../services/auth_service.dart';
import '../services/firestore_service.dart';
import '../utils/relative_time.dart';
import '../widgets/action_button.dart';
import '../widgets/status_badge.dart';
import 'activity_log_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final FirestoreService _firestoreService = FirestoreService();
  final AuthService _authService = AuthService();

  // Tracks the command_id we sent locally, so we can show a success/failure
  // SnackBar exactly once when the agent's status update for it arrives.
  String? _pendingCommandId;
  bool _sending = false;
  bool _claiming = false;

  Future<void> _send(String command) async {
    setState(() => _sending = true);
    try {
      final commandId = await _firestoreService.sendCommand(kDeviceId, command);
      _pendingCommandId = commandId;
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Sent: $command')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to send command: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _claim(String uid) async {
    setState(() => _claiming = true);
    try {
      await _firestoreService.claimDevice(kDeviceId, uid);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to claim device: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _claiming = false);
    }
  }

  void _maybeShowResultSnackBar(Device device) {
    if (device.commandId == null || device.commandId != _pendingCommandId) {
      return;
    }
    if (device.status == 'executed') {
      _pendingCommandId = null;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('${device.command} executed successfully')),
      );
    } else if (device.status == 'failed') {
      _pendingCommandId = null;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('${device.command} failed: ${device.lastError ?? "unknown error"}')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final uid = _authService.currentUser!.uid;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Remote Device Manager'),
        actions: [
          IconButton(
            icon: const Icon(Icons.history),
            tooltip: 'Activity Log',
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const ActivityLogScreen()),
            ),
          ),
          IconButton(
            icon: const Icon(Icons.logout),
            tooltip: 'Logout',
            onPressed: () => _authService.signOut(),
          ),
        ],
      ),
      body: StreamBuilder<Device?>(
        stream: _firestoreService.watchDevice(kDeviceId),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            final error = snapshot.error;
            final isPermissionDenied =
                error is FirebaseException && error.code == 'permission-denied';
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text(
                  isPermissionDenied
                      ? 'This device belongs to another account, or you don\'t '
                          'have access to it.'
                      : 'Could not load device data:\n$error',
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Colors.red),
                ),
              ),
            );
          }

          final device = snapshot.data;
          if (device == null) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'No device found. Make sure the laptop agent has run at '
                  'least once to create its Firestore document.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }

          if (device.isUnclaimed) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Text(
                      'This device is not yet linked to an account.',
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: _claiming ? null : () => _claim(uid),
                      child: _claiming
                          ? const SizedBox(
                              width: 20,
                              height: 20,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text('Claim this device'),
                    ),
                  ],
                ),
              ),
            );
          }

          if (!device.isOwnedBy(uid)) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'This device is linked to a different account.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.red),
                ),
              ),
            );
          }

          // Fire-and-forget: detect a status transition for our own command
          // without blocking the build method.
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (mounted) _maybeShowResultSnackBar(device);
          });

          final buttonsEnabled = !_sending && !device.isCommandInFlight;

          return Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                StatusBadge(isOnline: device.isOnline),
                const SizedBox(height: 16),
                Text(
                  'Device Name: ${device.deviceName ?? kDeviceId}',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 4),
                Text(
                  'OS Version: ${device.osVersion ?? "—"}',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 4),
                Text(
                  'CPU Usage: ${device.cpuUsagePercent != null ? "${device.cpuUsagePercent}%" : "—"}',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 4),
                Text(
                  'RAM Usage: ${device.ramUsagePercent != null ? "${device.ramUsagePercent}%" : "—"}',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 4),
                Text(
                  'Battery: ${device.batteryPercentage != null ? "${device.batteryPercentage}%" : "—"}',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                const SizedBox(height: 4),
                Text(
                  'Last Seen: ${formatRelativeTime(device.lastSeenOnline, fallback: "never")}',
                  style: Theme.of(context).textTheme.bodyLarge,
                ),
                if (device.isCommandInFlight) ...[
                  const SizedBox(height: 16),
                  Row(
                    children: const [
                      SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      ),
                      SizedBox(width: 8),
                      Text('Waiting for device to respond...'),
                    ],
                  ),
                ],
                const SizedBox(height: 32),
                Expanded(
                  child: GridView.count(
                    crossAxisCount: 2,
                    mainAxisSpacing: 16,
                    crossAxisSpacing: 16,
                    childAspectRatio: 2.2,
                    children: [
                      ActionButton(
                        label: 'Shutdown',
                        icon: Icons.power_settings_new,
                        enabled: buttonsEnabled,
                        onPressed: () => _send('shutdown'),
                      ),
                      ActionButton(
                        label: 'Restart',
                        icon: Icons.restart_alt,
                        enabled: buttonsEnabled,
                        onPressed: () => _send('restart'),
                      ),
                      ActionButton(
                        label: 'Sleep',
                        icon: Icons.bedtime,
                        enabled: buttonsEnabled,
                        onPressed: () => _send('sleep'),
                      ),
                      ActionButton(
                        label: 'Lock',
                        icon: Icons.lock,
                        enabled: buttonsEnabled,
                        onPressed: () => _send('lock'),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
