import { useState, useEffect } from "react";

export function useStageSocket({
  socket,
  code,
  userId,
  enabled = true,
  setState,
  setListenerCount,
  onAuthError,
}) {
  const [connected, setConnected] = useState(false);
  const [socketError, setSocketError] = useState(null);

  useEffect(() => {
    if (!socket || !enabled || !code) return;

    let mounted = true;
    setSocketError(null);

    const handleConnect = () => {
      if (!mounted) return;
      setConnected(true);
      setSocketError(null);
      socket.emit("join_room", { code, user_id: userId });
    };

    const handleDisconnect = () => {
      if (!mounted) return;
      setConnected(false);
    };

    const handleConnectError = async (err) => {
      if (!mounted) return;
      setConnected(false);
      const message = err?.message || "";
      if (
        onAuthError &&
        (message.includes("token") || message.includes("Authentication"))
      ) {
        const refreshed = await onAuthError();
        if (!refreshed && mounted) {
          setSocketError("Session expired. Please sign in again.");
        }
      }
    };

    const handleError = (payload) => {
      if (!mounted) return;
      if (payload?.message === "Room not found") {
        setSocketError("Room not found or has expired.");
      }
    };

    const handleListenerCount = ({ count }) => {
      if (!mounted) return;
      if (setListenerCount) {
        setListenerCount(count);
      }
    };

    const handlePlaybackSynced = (data) => {
      if (!mounted) return;
      setState((prev) => ({
        ...prev,
        now_playing: data.now_playing !== undefined ? data.now_playing : prev?.now_playing,
        is_playing: data.is_playing ?? prev?.is_playing ?? false,
        elapsed_seconds: data.elapsed_seconds ?? prev?.elapsed_seconds ?? 0,
      }));
    };

    const handleQueueSynced = (data) => {
      if (!mounted) return;
      setState((prev) => ({
        ...prev,
        queue: data.queue !== undefined ? data.queue : prev?.queue,
        now_playing: data.now_playing !== undefined ? data.now_playing : prev?.now_playing,
        is_playing: data.is_playing ?? prev?.is_playing ?? false,
        elapsed_seconds: data.elapsed_seconds ?? prev?.elapsed_seconds ?? 0,
      }));
    };

    socket.on("connect", handleConnect);
    socket.on("disconnect", handleDisconnect);
    socket.on("connect_error", handleConnectError);
    socket.on("error", handleError);
    socket.on("listener_count", handleListenerCount);
    socket.on("playback_synced", handlePlaybackSynced);
    socket.on("queue_synced", handleQueueSynced);

    if (socket.connected) {
      handleConnect();
    } else {
      socket.connect();
    }

    return () => {
      mounted = false;
      if (socket.connected) {
        socket.emit("leave_room", { code });
      }
      socket.off("connect", handleConnect);
      socket.off("disconnect", handleDisconnect);
      socket.off("connect_error", handleConnectError);
      socket.off("error", handleError);
      socket.off("listener_count", handleListenerCount);
      socket.off("playback_synced", handlePlaybackSynced);
      socket.off("queue_synced", handleQueueSynced);
    };
  }, [socket, code, userId, enabled, setState, setListenerCount, onAuthError]);

  return { connected, socketError };
}
