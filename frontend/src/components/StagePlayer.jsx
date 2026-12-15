import YouTube from "react-youtube";
import { Music2, SkipForward, Crown } from "lucide-react";

import { useYouTubePlayer } from "../hooks/useYouTubePlayer";
import { getSafeThumbnailUrl, isValidYouTubeVideoId } from "../utils/youtube";
import PlaybackControls from "./stage/PlaybackControls";
import AudioVisualizer from "./stage/AudioVisualizer";

export default function StagePlayer({
  _roomCode,
  isHost,
  nowPlaying,
  onReady,
  playerRef,
  isPlaying,
  elapsedSeconds,
  onNext,
}) {
  const {
    videoId,
    progress,
    opts,
    onStateChange,
    handleYouTubeReady,
    trackDuration,
    progressPercent,
  } = useYouTubePlayer({
    nowPlaying,
    elapsedSeconds,
    isPlaying,
    isHost,
    onReady,
    playerRef,
  });

  const safeThumbnail = getSafeThumbnailUrl(nowPlaying?.thumbnail);
  const safeVideoId = isValidYouTubeVideoId(videoId) ? videoId : null;

  return (
    <div
      className="flex-1 min-h-0 flex flex-col relative overflow-hidden"
      style={{
        backgroundImage:
          "radial-gradient(60% 50% at 50% 35%, rgba(245,44,155,0.12), transparent 70%)",
      }}
    >
      {/* Top Action Bar */}
      <div className="flex items-center justify-between px-6 pt-5 shrink-0">
        {isHost ? (
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold bg-aura-pink/15 text-aura-pink px-2.5 py-1 rounded-full border border-aura-pink/25">
            <Crown className="w-3 h-3" />
            Host Controls
          </span>
        ) : (
          <span className="text-[11px] text-white/40">Synced to host</span>
        )}

        <button
          type="button"
          onClick={onNext}
          disabled={!isHost || !onNext}
          className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all disabled:opacity-30 disabled:cursor-not-allowed ${
            isHost
              ? "bg-white/8 hover:bg-aura-pink/20 border border-white/12 hover:border-aura-pink/40 text-white cursor-pointer active:scale-95"
              : "bg-white/5 border border-white/10 text-white/40"
          }`}
        >
          <span>Next</span>
          <SkipForward className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Main Stage Center */}
      <div className="flex-1 flex flex-col items-center justify-center px-6 py-6 gap-6 min-h-0">
        <div
          className={`w-56 h-56 lg:w-72 lg:h-72 rounded-3xl overflow-hidden border transition-shadow duration-300 shrink-0 ${
            isPlaying
              ? "border-aura-pink/35 shadow-[0_16px_48px_rgba(245,44,155,0.18)]"
              : "border-white/10 shadow-2xl"
          }`}
        >
          {safeThumbnail ? (
            <img
              src={safeThumbnail}
              alt={nowPlaying.title}
              decoding="async"
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="w-full h-full bg-gradient-to-br from-aura-purple/15 via-aura-pink/10 to-transparent flex items-center justify-center">
              <div className="w-16 h-16 rounded-2xl bg-white/6 flex items-center justify-center border border-white/10">
                <Music2 className="w-8 h-8 text-white/30" />
              </div>
            </div>
          )}
        </div>

        <div className="text-center max-w-md w-full space-y-1">
          <h2 className="text-xl lg:text-2xl font-bold text-white truncate">
            {nowPlaying?.title || "No track playing"}
          </h2>
          <p className="text-white/55 text-sm truncate">
            {nowPlaying?.artist || "Add a track to the queue to begin"}
          </p>
        </div>

        <PlaybackControls
          trackDuration={trackDuration}
          progressPercent={progressPercent}
          progress={progress}
        />

        <AudioVisualizer isPlaying={isPlaying} videoId={videoId} />
      </div>

      {safeVideoId && (
        <div className="w-0 h-0 overflow-hidden opacity-0 pointer-events-none">
          <YouTube
            videoId={safeVideoId}
            opts={opts}
            onStateChange={onStateChange}
            onReady={handleYouTubeReady}
            onError={(e) => console.error("YouTube Player Error:", e.data)}
          />
        </div>
      )}
    </div>
  );
}
