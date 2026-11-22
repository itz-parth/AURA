import { useRef } from "react";
import YouTube from "react-youtube";
import { Music2 } from "lucide-react";
import { motion } from "framer-motion";

import { useYouTubePlayer } from "../hooks/useYouTubePlayer";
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
  socket,
  userId,
}) {
  const localPlayerRef = useRef(null);

  const {
    videoId,
    progress,
    volume,
    isMuted,
    opts,
    onStateChange,
    handleYouTubeReady,
    togglePlayback,
    previousTrack,
    nextTrack,
    setVolume,
    setIsMuted,
    trackDuration,
    progressPercent,
  } = useYouTubePlayer({
    nowPlaying,
    elapsedSeconds,
    isPlaying,
    isHost,
    onReady,
    playerRef,
    socket,
    userId,
  });

  return (
    <div className="flex-1 min-h-0 flex flex-col relative overflow-hidden">
      <div
        className="absolute inset-0 -z-10 bg-[#080A16] radial-gradient bg-gradient-to-br from-aura-purple/20 via-aura-pink/10 to-transparent blur-[100px]"
      />

      <div className="relative flex-1 flex flex-col items-center justify-center p-6 lg:p-12">
        <button
          onClick={nextTrack}
          disabled={!isHost}
          className={`absolute top-4 right-4 px-4 py-2 rounded-full text-xs font-semibold tracking-wide uppercase transition-all disabled:opacity-30 disabled:cursor-not-allowed ${!isHost ? "bg-white/5 border border-white/10 text-white/40" : "bg-aura-pink/10 border border-aura-pink/30 text-white hover:bg-aura-pink/20 hover:border-aura-pink/50 hover:text-white hover:shadow-[0_0_20px_rgba(245,44,155,0.5)] active:scale-95"}`}
        >
          Next
        </button>
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.9 }}
          className="relative group"
        >
            <div
              className="w-64 h-64 lg:w-80 lg:h-80 rounded-[2rem] overflow-hidden shadow-2xl border border-white/10 relative group"
            >
            {nowPlaying?.thumbnail ? (
              <img
                src={nowPlaying.thumbnail}
                alt={nowPlaying.title}
                className="w-full h-full object-cover"
              />
            ) : (
              <div className="w-full h-full bg-gradient-to-br from-aura-purple/20 via-aura-pink/10 to-aura-cyan/10 flex items-center justify-center">
              <div className="w-20 h-20 rounded-full bg-white/10 flex items-center justify-center border border-white/20">
                <Music2 className="w-10 h-10 text-white/30" />
                </div>
              </div>
            )}
            <div className="absolute inset-0 rounded-[2rem] border border-white/20 blur-[6px]" />

            {isPlaying && (
              <div className="absolute inset-0 rounded-full border-2 border-white/10 animate-spin-slow" />
            )}
          </div>

          <div className="mt-8 lg:mt-12 text-center">
            <h2 className="text-2xl lg:text-3xl font-bold text-white leading-tight mb-2">
              {nowPlaying?.title || "No music playing"}
            </h2>
            <p className="text-white/60 text-sm lg:text-base mb-1">
              {nowPlaying?.artist || "Unknown artist"}
            </p>
            {isHost && (
              <span className="text-xs bg-aura-pink/10 text-aura-pink px-2 py-1 rounded-full border border-aura-pink/20">
                HOST
              </span>
            )}
          </div>
        </motion.div>

        <PlaybackControls
          isHost={isHost}
          isPlaying={isPlaying}
          videoId={videoId}
          trackDuration={trackDuration}
          progressPercent={progressPercent}
          progress={progress}
          onTogglePlayback={togglePlayback}
          onPreviousTrack={previousTrack}
          onMuteToggle={() => setIsMuted((v) => !v)}
          volume={volume}
          isMuted={isMuted}
          setVolume={setVolume}
          setIsMuted={setIsMuted}
        />

        <AudioVisualizer isPlaying={isPlaying} videoId={videoId} />
      </div>

      {videoId && (
        <div className="w-48 h-28 opacity-0 pointer-events-none">
          <YouTube
            videoId={videoId}
            opts={opts}
            onStateChange={onStateChange}
            onReady={handleYouTubeReady}
            onError={(e) => console.error("YouTube Player Error:", e.data)}
            ref={localPlayerRef}
          />
        </div>
      )}
    </div>
  );
}
