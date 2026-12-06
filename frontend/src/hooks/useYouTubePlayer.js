import { useState, useRef, useEffect } from "react";

export function useYouTubePlayer({ nowPlaying, elapsedSeconds, isPlaying, isHost, onReady, playerRef }) {
  const [progress, setProgress] = useState(elapsedSeconds || 0);
  const localPlayerRef = useRef(null);
  const progressTimerRef = useRef(null);
  const isSyncingRef = useRef(false);
  const prevVideoIdRef = useRef(nowPlaying?.videoId || null);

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
    if (nowPlaying && localPlayerRef.current) {
      const p = localPlayerRef.current;
      try {
        if (p.getVideoData && p.getVideoData().video_id !== nowPlaying.videoId) {
          p.loadVideoById(nowPlaying.videoId, 0);
          setProgress(0);
        }
      } catch (err) {
        console.error("YouTube ready load failed:", err);
      }
    }
    startProgressTimer();
  };

  const onStateChange = (event) => {
    if (!isHost) return;
    const ended = event.data === 0;
    const playing = event.data === 1;
    const paused = event.data === 2;
    if (ended) {
      stopProgressTimer();
      setProgress(0);
    } else if (!playing && !paused) {
      stopProgressTimer();
    } else if (playing) {
      startProgressTimer();
    }
  };

  const trackDuration = _parseDuration(nowPlaying?.duration);
  const trackDurationRef = useRef(trackDuration);
  trackDurationRef.current = trackDuration;

  const startProgressTimer = () => {
    stopProgressTimer();
    progressTimerRef.current = setInterval(() => {
      setProgress((p) => {
        const dur = trackDurationRef.current;
        if (dur > 0 && p >= dur) return dur;
        return p + 1;
      });
    }, 1000);
  };

  const stopProgressTimer = () => {
    if (progressTimerRef.current) {
      clearInterval(progressTimerRef.current);
      progressTimerRef.current = null;
    }
  };

  // Pause progress timer when tab is hidden to avoid unnecessary re-renders
  useEffect(() => {
    const onVisibilityChange = () => {
      if (document.hidden) {
        stopProgressTimer();
      } else if (isPlaying && localPlayerRef.current) {
        if (isHost && elapsedSeconds != null) {
          const p = localPlayerRef.current;
          try {
            const currentTime = p.getCurrentTime();
            const target = elapsedSeconds || 0;
            if (Math.abs(currentTime - target) > 0.5) {
              p.seekTo(target, true);
            }
          } catch (err) {
            console.error("YouTube seek on visibility restore failed:", err);
          }
          setProgress(target);
        }
        startProgressTimer();
      }
    };
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => document.removeEventListener("visibilitychange", onVisibilityChange);
  }, [isPlaying, isHost, elapsedSeconds]);

  // Reset progress whenever the active video changes or playback clears
  useEffect(() => {
    if (!videoId) {
      prevVideoIdRef.current = null;
      localPlayerRef.current = null;
      setProgress(0);
      stopProgressTimer();
      return;
    }

    if (prevVideoIdRef.current !== videoId) {
      prevVideoIdRef.current = videoId;
      setProgress(isHost ? 0 : (elapsedSeconds || 0));
      if (isPlaying) {
        startProgressTimer();
      } else {
        stopProgressTimer();
      }
    }
  }, [videoId, isHost, isPlaying, elapsedSeconds]);

  // Load video when nowPlaying changes or on initial mount
  useEffect(() => {
    if (!nowPlaying) {
      return;
    }
    if (!localPlayerRef.current) return;
    const p = localPlayerRef.current;
    try {
      if (p.getVideoData && p.getVideoData().video_id !== nowPlaying.videoId) {
        isSyncingRef.current = true;
        try {
          p.loadVideoById(nowPlaying.videoId, 0);
          setProgress(0);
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
    } catch (err) {
      console.error("YouTube getVideoData failed:", err);
    }
  }, [nowPlaying, elapsedSeconds, isPlaying, localPlayerRef.current]);

  // Auto-play when isPlaying becomes true (for listeners receiving sync).
  // Host skips this: host controls playback locally.
  useEffect(() => {
    if (isHost) return;
    if (!isPlaying || !localPlayerRef.current || isSyncingRef.current) return;
    isSyncingRef.current = false;
    localPlayerRef.current.playVideo();
    startProgressTimer();
  }, [isPlaying, localPlayerRef.current, isHost]);

  // Pause when isPlaying becomes false (for listeners receiving sync).
  // Host skips this: host controls playback locally.
  useEffect(() => {
    if (isHost) return;
    if (isPlaying || !localPlayerRef.current || isSyncingRef.current) return;
    isSyncingRef.current = false;
    localPlayerRef.current.pauseVideo();
    stopProgressTimer();
  }, [isPlaying, localPlayerRef.current, isHost]);

  // Seek to synced elapsed time when it changes (polling / socket sync).
  // Host skips this: the host's local player is the source of truth.
  useEffect(() => {
    if (isHost) return;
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
  }, [elapsedSeconds, nowPlaying, localPlayerRef.current, isHost]);

  // Sync local progress timer to server elapsed time when it changes.
  // Host skips this: the host's local timer drives progress.
  useEffect(() => {
    if (isHost) return;
    if (elapsedSeconds == null || isSyncingRef.current) return;
    setProgress(elapsedSeconds);
  }, [elapsedSeconds, isHost]);

  useEffect(() => {
    return () => stopProgressTimer();
  }, []);

  const progressPercent = trackDuration > 0 ? Math.min((progress / trackDuration) * 100, 100) : 0;

  return {
    videoId,
    progress,
    opts,
    onStateChange,
    handleYouTubeReady,
    trackDuration,
    progressPercent,
  };
}
