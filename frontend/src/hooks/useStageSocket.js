import { useState, useEffect } from "react";

export function useStageSocket({ socket, code, userId, setState, setListenerCount }) {
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (!socket) return;

    let mounted = true;

    const handleConnect = () => {
      if (!mounted) return;
      setConnected(true);
      socket.emit("join_room", { code, user_id: userId });
    };

    const handleDisconnect = () => {
      if (!mounted) return;
      setConnected(false);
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
      socket.off("connect", handleConnect);
      socket.off("disconnect", handleDisconnect);
      socket.off("listener_count", handleListenerCount);
      socket.off("playback_synced", handlePlaybackSynced);
      socket.off("queue_synced", handleQueueSynced);
    };
  }, [socket, code, userId, setState, setListenerCount]);

  return { connected };
}
