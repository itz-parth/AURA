export default function PlaybackControls({
  trackDuration,
  progressPercent,
  progress,
}) {
  return (
    <div className="mt-8 lg:mt-12 w-full flex flex-col items-center gap-6 relative">
      <div className="w-full max-w-[1000px]">
        <div className="flex items-center gap-2 mb-2 text-xs text-white/50">
          <span className="text-white/40">
            {Math.floor(progress / 60)}:{Math.floor(progress % 60).toString().padStart(2, "0")}
          </span>
          <span className="ml-auto text-white/40">
            {Math.floor(trackDuration / 60)}:{Math.floor(trackDuration % 60).toString().padStart(2, "0")}
          </span>
        </div>
        <div className="relative h-2 bg-white/10 rounded-full cursor-pointer group">
          <div
            className="absolute left-0 top-0 h-full bg-gradient-to-r from-aura-pink to-aura-purple rounded-full transition-all duration-100"
            style={{ width: `${Math.min(progressPercent, 100)}%` }}
          />
          <div
            className="absolute left-0 top-1/2 -translate-y-1/2 -translate-x-1/2 w-3 h-3 bg-white rounded-full shadow-md opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
            style={{ left: `${Math.min(progressPercent, 100)}%` }}
          />
        </div>
      </div>
    </div>
  );
}
