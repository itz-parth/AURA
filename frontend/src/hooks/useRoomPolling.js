import { useState, useEffect, useRef } from "react";
import { request } from "../services/api";

const ROOM_CODE_RE = /^\d{6}$/;

export function useRoomPolling({ code, token, userId }) {
  const isValidCode = typeof code === "string" && ROOM_CODE_RE.test(code);
  const [state, setState] = useState(null);
  const [loaded, setLoaded] = useState(false);
  const [isHost, setIsHost] = useState(false);
  const [error, setError] = useState(null);
  const intervalRef = useRef(null);
  const mountedRef = useRef(true);
  const firstPollDoneRef = useRef(false);

  const stopPolling = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  };

  async function init() {
    if (!isValidCode) return;
    try {
      const res = await request(`/rooms/${encodeURIComponent(code)}`, { token });
      if (!res.ok) return;
      const data = await res.json();
      if (!mountedRef.current) return;
      setIsHost(Boolean(userId && data.room?.host_id === userId));
    } catch (err) {
      console.error(err);
    }
  }

  async function poll() {
    if (!mountedRef.current || !isValidCode) return;
    try {
      const res = await request(`/rooms/${encodeURIComponent(code)}/state`, { token });
      if (!res.ok) {
        console.error(`Room state poll failed: ${res.status}`);
        if (!mountedRef.current) return;
        if (res.status === 404) {
          setError("Room not found or has expired.");
          stopPolling();
        } else if (!firstPollDoneRef.current) {
          setError("Unable to load room. Please try again.");
        }
        return;
      }
      const data = await res.json();
      if (!mountedRef.current) return;
      setError(null);
      setState(data);
      if (!firstPollDoneRef.current) {
        firstPollDoneRef.current = true;
        setLoaded(true);
      }
    } catch (err) {
      console.error(err);
      if (mountedRef.current && !firstPollDoneRef.current) {
        setError("Unable to connect to the server. Please try again.");
      }
    }
  }

  useEffect(() => {
    mountedRef.current = true;
    firstPollDoneRef.current = false;
    setLoaded(false);
    setError(null);
    setIsHost(false);

    if (!isValidCode) {
      setError("Invalid room code.");
      return;
    }

    init();
    poll();
    intervalRef.current = setInterval(poll, 3000);

    const onVisibilityChange = () => {
      if (document.hidden) {
        stopPolling();
      } else {
        poll();
        intervalRef.current = setInterval(poll, 3000);
      }
    };
    document.addEventListener("visibilitychange", onVisibilityChange);

    return () => {
      mountedRef.current = false;
      stopPolling();
      document.removeEventListener("visibilitychange", onVisibilityChange);
    };
  }, [code, isValidCode, token, userId]);

  return { state, setState, loaded, isHost, error };
}
