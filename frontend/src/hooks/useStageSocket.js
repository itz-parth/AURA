import { useState, useEffect } from "react";

export function useStageSocket({ socket, code, userId, setState, setListenerCount }) {
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    let mounted = true;

    const handleConnect = () => {
      if (!mounted) return;
      setConnected(true);
      socket.emit("join_room", { code, user_id: userId });
    };

    socket.on("connect", handleConnect);
    socket.on("disconnect", () => {
      if (!mounted) return;
      setConnected(false);
    });

    socket.on("listener_count", ({ count }) => {
      if (!mounted) return;
      if (setListenerCount) {
        setListenerCount(count);
      }
    });

    if (socket.connected) {
      handleConnect();
    }

    socket.on("playback_synced", (data) => {
      if (!mounted) return;
      setState((prev) => ({
        ...prev,
        now_playing: data.now_playing || prev?.now_playing,
        elapsed_seconds: data.elapsed_seconds || 0,
      }));
    });

    socket.on("queue_synced", (data) => {
      if (!mounted) return;
      setState((prev) => ({
        ...prev,
        queue: data.queue !== undefined ? data.queue : prev?.queue,
        now_playing: data.now_playing !== undefined ? data.now_playing : prev?.now_playing,
        is_playing: data.is_playing ?? prev?.is_playing ?? false,
        elapsed_seconds: data.elapsed_seconds ?? prev?.elapsed_seconds ?? 0,
      }));
    });

    socket.on("chat_message", () => {
      // ChatPanel handles its own socket listener internally
    });

    return () => {
      mounted = false;
      socket.off("connect", handleConnect);
      socket.off("disconnect");
      socket.off("listener_count");
      socket.off("playback_synced");
      socket.off("queue_synced");
      socket.off("chat_message");
    };
  }, [socket, code, userId, setState, setListenerCount]);

  return { connected };
}
