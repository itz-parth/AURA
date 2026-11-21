import { useState, useRef, useEffect } from "react";

export function useYouTubePlayer({ nowPlaying, elapsedSeconds, isPlaying, isHost, onReady, playerRef, socket, userId }) {
  const [progress, setProgress] = useState(elapsedSeconds || 0);
  const [volume, setVolume] = useState(100);
  const [isMuted, setIsMuted] = useState(true);
  const localPlayerRef = useRef(null);
  const progressTimerRef = useRef(null);
  const isSyncingRef = useRef(false);

  const videoId = nowPlaying?.videoId || null;

  const _parseDuration = (value) => {
    if (value == null) return 0;
    if (typeof value === "number") return value;
    if (typeof value === "string") {
      const parts = value.split(":").map(Number);
      if (parts.every((n) => Number.isInteger(n))) {
        if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
        if (parts.length === 2) return parts[0] * 60 + parts[1];
        if (parts.length === 1) return parts[0];
      }
    }
    return 0;
  };

  const opts = {
    height: "100%",
    width: "100%",
    playerVars: {
      autoplay: 1,
      controls: 0,
      modestbranding: 1,
      rel: 0,
      disablekb: 1,
      muted: 1,
    },
  };

  const handleYouTubeReady = (event) => {
    if (onReady) onReady(event.target);
    localPlayerRef.current = event.target;
    if (playerRef.current) {
      playerRef.current = event.target;
    }
    startProgressTimer();
  };

  const onStateChange = (event) => {
    if (!isHost) return;
    const playing = event.data === 1;
    const paused = event.data === 2;
    if (!playing && !paused) {
      stopProgressTimer();
    } else if (playing) {
      startProgressTimer();
    }
  };

  const startProgressTimer = () => {
    stopProgressTimer();
    progressTimerRef.current = setInterval(() => {
      setProgress((p) => p + 1);
    }, 1000);
  };

  const stopProgressTimer = () => {
    if (progressTimerRef.current) {
      clearInterval(progressTimerRef.current);
      progressTimerRef.current = null;
    }
  };

  // Load video when nowPlaying changes or on initial mount
  useEffect(() => {
    if (!nowPlaying || !localPlayerRef.current) return;
    const p = localPlayerRef.current;
    if (p.getVideoData && p.getVideoData().video_id !== nowPlaying.videoId) {
      isSyncingRef.current = true;
      try {
        p.loadVideoById(nowPlaying.videoId, elapsedSeconds || 0);
        if (isPlaying) {
          p.playVideo();
        }
        startProgressTimer();
      } catch (err) {
        console.error("YouTube loadVideoById failed:", err);
      } finally {
        isSyncingRef.current = false;
      }
    }
  }, [nowPlaying, elapsedSeconds, isPlaying, localPlayerRef.current]);

  // Auto-play when isPlaying becomes true (for listeners receiving sync)
  useEffect(() => {
    if (!isPlaying || !localPlayerRef.current || isSyncingRef.current) return;
    isSyncingRef.current = false;
    localPlayerRef.current.playVideo();
    startProgressTimer();
  }, [isPlaying, localPlayerRef.current]);

  // Pause when isPlaying becomes false (for listeners receiving sync)
  useEffect(() => {
    if (isPlaying || !localPlayerRef.current || isSyncingRef.current) return;
    isSyncingRef.current = false;
    localPlayerRef.current.pauseVideo();
    stopProgressTimer();
  }, [isPlaying, localPlayerRef.current]);

  // Seek to synced elapsed time when it changes (polling / socket sync)
  useEffect(() => {
    if (!localPlayerRef.current || !nowPlaying || isSyncingRef.current) return;
    const p = localPlayerRef.current;
    try {
      const currentTime = p.getCurrentTime();
      const target = elapsedSeconds || 0;
      if (Math.abs(currentTime - target) > 0.5) {
        p.seekTo(target, true);
      }
    } catch (err) {
      console.error("YouTube seek failed:", err);
    }
  }, [elapsedSeconds, nowPlaying, localPlayerRef.current]);

  // Sync local progress timer to server elapsed time when it changes
  useEffect(() => {
    if (elapsedSeconds == null || isSyncingRef.current) return;
    setProgress(elapsedSeconds);
  }, [elapsedSeconds]);

  useEffect(() => {
    if (!localPlayerRef.current) return;
    if (isMuted) {
      localPlayerRef.current.mute();
    } else {
      localPlayerRef.current.unMute();
      localPlayerRef.current.setVolume(volume);
    }
  }, [isMuted, volume, localPlayerRef]);

  useEffect(() => {
    return () => stopProgressTimer();
  }, []);

  const togglePlayback = () => {
    if (!isHost || !localPlayerRef.current) return;
    const p = localPlayerRef.current;
    if (isPlaying) {
      p.pauseVideo();
      stopProgressTimer();
    } else {
      p.playVideo();
      startProgressTimer();
    }
    // Sync play/pause state to all clients
    if (socket && nowPlaying && userId) {
      socket.emit("sync_playback", {
        code: nowPlaying.code || "",
        user_id: userId,
        now_playing: nowPlaying,
        is_playing: !isPlaying,
      });
    }
  };

  const previousTrack = () => {
    if (!isHost) return;
    if (localPlayerRef.current) {
      localPlayerRef.current.seekTo(0, true);
    }
  };

  const nextTrack = () => {
    if (!isHost) return;
    if (localPlayerRef.current) {
      const current = localPlayerRef.current.getCurrentTime();
      const duration = localPlayerRef.current.getDuration();
      if (current >= duration - 1) return;
      localPlayerRef.current.seekTo(duration, true);
    }
  };

  const trackDuration = _parseDuration(nowPlaying?.duration);
  const progressPercent = trackDuration > 0 ? (progress / trackDuration) * 100 : 0;

  return {
    videoId,
    progress,
    volume,
    isMuted,
    localPlayerRef,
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
  };
}
