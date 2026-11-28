import { useState, useEffect, useRef } from "react";
import { request } from "../services/api";

export function useRoomPolling({ code, token, userId }) {
  const [state, setState] = useState(null);
  const [loaded, setLoaded] = useState(false);
  const [isHost, setIsHost] = useState(false);
  const intervalRef = useRef(null);
  const mountedRef = useRef(true);
  const firstPollDoneRef = useRef(false);

  async function init() {
    try {
      const res = await request(`/rooms/${code}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!mountedRef.current) return;
      setIsHost(data.room.host_id === userId);
    } catch (err) {
      console.error(err);
    }
  }

  async function poll() {
    if (!mountedRef.current) return;
    try {
      const res = await request(`/rooms/${code}/state`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        console.error(`Room state poll failed: ${res.status}`);
        return;
      }
      const data = await res.json();
      if (!mountedRef.current) return;
      setState(data);
      if (!firstPollDoneRef.current) {
        firstPollDoneRef.current = true;
        setLoaded(true);
      }
    } catch (err) {
      console.error(err);
    }
  }

  useEffect(() => {
    mountedRef.current = true;
    firstPollDoneRef.current = false;

    init();
    poll();
    intervalRef.current = setInterval(poll, 3000);

    const onVisibilityChange = () => {
      if (document.hidden) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      } else {
        poll();
        intervalRef.current = setInterval(poll, 3000);
      }
    };
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      mountedRef.current = false;
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, [code, token, userId]);

  return { state, setState, loaded, isHost };
}
