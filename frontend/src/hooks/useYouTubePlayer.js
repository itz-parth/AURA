import { useState, useRef, useEffect } from "react";
import { isValidYouTubeVideoId } from "../utils/youtube";

export function useYouTubePlayer({ nowPlaying, elapsedSeconds, isPlaying, isHost, onReady, playerRef }) {
  const [progress, setProgress] = useState(elapsedSeconds || 0);
  const localPlayerRef = useRef(null);
  const progressTimerRef = useRef(null);
  const isSyncingRef = useRef(false);
  const videoId = isValidYouTubeVideoId(nowPlaying?.videoId) ? nowPlaying.videoId : null;
  const prevVideoIdRef = useRef(videoId);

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
      origin: typeof window !== "undefined" ? window.location.origin : undefined,
    },
  };

  const handleYouTubeReady = (event) => {
    if (onReady) onReady(event.target);
    localPlayerRef.current = event.target;
    if (playerRef.current) {
      playerRef.current = event.target;
    }
    if (videoId && localPlayerRef.current) {
      const p = localPlayerRef.current;
      const target = elapsedSeconds ?? 0;
      try {
        if (p.getVideoData && p.getVideoData().video_id !== videoId) {
          p.loadVideoById(videoId, target);
        } else if (target > 0) {
          p.seekTo(target, true);
        }
        setProgress(target);
        if (isPlaying) {
          p.playVideo();
        } else {
          p.pauseVideo();
        }
      } catch (err) {
        console.error("YouTube ready load failed:", err);
      }
    }
    if (isPlaying) {
      startProgressTimer();
    } else {
      stopProgressTimer();
    }
  };

  const onStateChange = (event) => {
    if (!isHost) return;
    const ended = event.data === 0;
    const playing = event.data === 1;
    if (ended) {
      stopProgressTimer();
      setProgress(0);
    } else if (!playing) {
      stopProgressTimer();
    } else {
      startProgressTimer();
    }
  };

  const trackDuration = _parseDuration(nowPlaying?.duration);
  const trackDurationRef = useRef(trackDuration);
  trackDurationRef.current = trackDuration;

  const startProgressTimer = () => {
    stopProgressTimer();
    progressTimerRef.current = setInterval(() => {
      const player = localPlayerRef.current;
      let current = null;
      if (player && typeof player.getCurrentTime === "function") {
        try {
          const time = player.getCurrentTime();
          if (Number.isFinite(time)) current = time;
        } catch {
          current = null;
        }
      }
      setProgress((prev) => {
        const dur = trackDurationRef.current;
        const next = current == null ? prev + 1 : current;
        return dur > 0 ? Math.min(next, dur) : next;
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
        return;
      }
      if (!isPlaying || !localPlayerRef.current) return;
      try {
        const time = localPlayerRef.current.getCurrentTime();
        if (Number.isFinite(time)) setProgress(time);
      } catch {
        // Player may not be ready yet; the next poll will resync it.
      }
      startProgressTimer();
    };
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => document.removeEventListener("visibilitychange", onVisibilityChange);
  }, [isPlaying]);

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
      setProgress(isHost ? 0 : (elapsedSeconds ?? 0));
      if (isPlaying) {
        startProgressTimer();
      } else {
        stopProgressTimer();
      }
    }
  }, [videoId, isHost, isPlaying, elapsedSeconds]);

  // Load video when nowPlaying changes or on initial mount
  useEffect(() => {
    if (!videoId) {
      return;
    }
    if (!localPlayerRef.current) return;
    const p = localPlayerRef.current;
    try {
      if (p.getVideoData && p.getVideoData().video_id !== videoId) {
        isSyncingRef.current = true;
        const target = elapsedSeconds ?? 0;
        try {
          p.loadVideoById(videoId, target);
          setProgress(target);
          if (isPlaying) {
            p.playVideo();
            startProgressTimer();
          } else {
            p.pauseVideo();
            stopProgressTimer();
          }
        } catch (err) {
          console.error("YouTube loadVideoById failed:", err);
        } finally {
          isSyncingRef.current = false;
        }
      }
    } catch (err) {
      console.error("YouTube getVideoData failed:", err);
    }
  }, [videoId, elapsedSeconds, isPlaying, localPlayerRef.current]);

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
    if (isHost || !isPlaying) return;
    if (!localPlayerRef.current || !nowPlaying || isSyncingRef.current) return;
    const p = localPlayerRef.current;
    try {
      const currentTime = p.getCurrentTime();
      const target = elapsedSeconds ?? 0;
      if (Math.abs(currentTime - target) > 0.5) {
        p.seekTo(target, true);
      }
    } catch (err) {
      console.error("YouTube seek failed:", err);
    }
  }, [elapsedSeconds, nowPlaying, localPlayerRef.current, isHost, isPlaying]);

  // Sync local progress timer to server elapsed time when it changes.
  // Host skips this: the host's local player drives progress.
  useEffect(() => {
    if (isHost) return;
    if (elapsedSeconds == null) return;
    const dur = trackDurationRef.current;
    setProgress(dur > 0 ? Math.min(elapsedSeconds, dur) : elapsedSeconds);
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
