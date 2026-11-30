function formatTime(seconds) {
  const safe = Math.max(0, Math.floor(seconds || 0));
  const mins = Math.floor(safe / 60);
  const secs = (safe % 60).toString().padStart(2, "0");
  return `${mins}:${secs}`;
}

export default function PlaybackControls({
  trackDuration,
  progressPercent,
  progress,
}) {
  const clamped = Math.min(Math.max(progressPercent || 0, 0), 100);

  return (
    <div className="w-full max-w-md flex flex-col gap-2">
      <div className="relative h-1.5 bg-white/10 rounded-full overflow-hidden">
        <div
          className="absolute inset-y-0 left-0 bg-gradient-to-r from-aura-pink to-aura-purple rounded-full transition-[width] duration-300 ease-linear"
          style={{ width: `${clamped}%` }}
        />
      </div>
      <div className="flex items-center justify-between text-[11px] text-white/45 tabular-nums">
        <span>{formatTime(progress)}</span>
        <span>{formatTime(trackDuration)}</span>
      </div>
    </div>
  );
}
