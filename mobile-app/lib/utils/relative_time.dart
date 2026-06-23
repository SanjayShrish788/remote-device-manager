String formatRelativeTime(DateTime? time, {String fallback = '—'}) {
  if (time == null) return fallback;
  final age = DateTime.now().difference(time);
  if (age.inSeconds < 60) return '${age.inSeconds}s ago';
  if (age.inMinutes < 60) return '${age.inMinutes}m ago';
  if (age.inHours < 24) return '${age.inHours}h ago';
  return '${age.inDays}d ago';
}
