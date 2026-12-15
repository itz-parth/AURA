import { useState, useRef, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Loader2, AlertCircle, ArrowLeft } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { request } from "../services/api";
import { useRoomPolling } from "../hooks/useRoomPolling";
import { useStageSocket } from "../hooks/useStageSocket";
import MobileTabBar from "../components/common/MobileTabBar";
import StageHeader from "../components/stage/StageHeader";
import StageBody from "../components/stage/StageBody";

const ROOM_CODE_RE = /^\d{6}$/;

export default function SyncStage() {
  const { code } = useParams();
  const isValidCode = typeof code === "string" && ROOM_CODE_RE.test(code);
  const navigate = useNavigate();
  const { token, user, socket, refreshAccessToken } = useAuth();
  const [showLeaveConfirm, setShowLeaveConfirm] = useState(false);
  const [listenerCount, setListenerCount] = useState(1);
  const [isMobile, setIsMobile] = useState(typeof window !== "undefined" && window.innerWidth < 1024);
  const playerRef = useRef(null);

  useEffect(() => {
    const handleResize = () => setIsMobile(window.innerWidth < 1024);
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  const { state, setState, loaded, isHost, error: pollError } = useRoomPolling({
    code,
    token,
    userId: user?.id,
  });
  const { connected, socketError } = useStageSocket({
    socket,
    code,
    userId: user?.id,
    enabled: loaded && isValidCode,
    setState,
    setListenerCount,
    onAuthError: refreshAccessToken,
  });

  const handleYouTubeReady = (player) => {
    // The player hook loads the video with the correct elapsed time.
    playerRef.current = player;
  };

  const handleCopyCode = () => {
    navigator.clipboard.writeText(code);
  };

  const handleLeave = () => {
    if (showLeaveConfirm) {
      navigate("/nexus");
    } else {
      setShowLeaveConfirm(true);
    }
  };

  const handleAddToQueue = (track) => {
    if (!isHost || !isValidCode) return;
    request(`/rooms/${encodeURIComponent(code)}/queue`, {
      method: "POST",
      body: track,
      token,
    })
      .then((res) => {
        if (!res.ok) throw new Error(`Failed to add to queue: ${res.status}`);
        return res.json();
      })
      .then((data) => {
        socket?.emit("sync_queue", {
          code,
          user_id: user?.id,
          queue: data.queue || [],
          now_playing: data.now_playing || null,
          is_playing: data.is_playing ?? false,
        });
      })
      .catch((err) => console.error(err));
  };

  const handleNext = () => {
    if (!isHost || !isValidCode) return;
    request(`/rooms/${encodeURIComponent(code)}/next`, {
      method: "POST",
      token,
    })
      .then((res) => {
        if (!res.ok) throw new Error(`Failed to advance track: ${res.status}`);
        return res.json();
      })
      .then((data) => {
        socket?.emit("sync_queue", {
          code,
          user_id: user?.id,
          queue: data.queue || [],
          now_playing: data.now_playing || null,
          is_playing: data.is_playing ?? false,
        });
      })
      .catch((err) => console.error(err));
  };

  const roomError = !isValidCode ? "Invalid room code." : (pollError || socketError);
  if (roomError) {
    return (
      <div className="min-h-screen bg-[#070812] text-white flex items-center justify-center p-6">
        <div className="max-w-sm w-full rounded-2xl bg-[#0e1022]/90 border border-white/10 p-6 text-center space-y-4 shadow-xl">
          <div className="w-11 h-11 rounded-2xl bg-red-500/15 border border-red-400/25 flex items-center justify-center text-red-400 mx-auto">
            <AlertCircle className="w-5 h-5" />
          </div>
          <div className="space-y-1">
            <h2 className="text-base font-bold text-white">Unable to join room</h2>
            <p className="text-xs text-white/60">{roomError}</p>
          </div>
          <button
            type="button"
            onClick={() => navigate("/nexus")}
            className="btn-gradient w-full h-10 rounded-xl text-xs font-semibold text-white inline-flex items-center justify-center gap-2 cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Nexus
          </button>
        </div>
      </div>
    );
  }

  if (!loaded) {
    return (
      <div className="min-h-screen bg-[#070812] text-white flex items-center justify-center p-6">
        <div className="flex items-center gap-2.5 text-sm text-white/60">
          <Loader2 className="w-4 h-4 animate-spin text-aura-pink" />
          <span>Tuning into room #{code}...</span>
        </div>
      </div>
    );
  }

  return (
    <div
      className="min-h-screen bg-[#070812] text-white overflow-hidden relative flex flex-col"
      style={{
        backgroundImage:
          "radial-gradient(60% 40% at 50% 0%, rgba(164,91,255,0.10), transparent 70%)",
      }}
    >
      <StageHeader
        code={code}
        connected={connected}
        listenerCount={listenerCount}
        handleCopyCode={handleCopyCode}
        handleLeave={handleLeave}
        showLeaveConfirm={showLeaveConfirm}
      />

      {showLeaveConfirm && (
        <div className="fixed top-20 right-6 z-50 bg-[#0e1022] border border-white/15 rounded-xl px-3.5 py-2 text-xs text-white/85 shadow-xl">
          Click Leave again to exit the room.
        </div>
      )}

      <main className="flex-1 py-4 px-5 lg:px-8 max-w-7xl w-full mx-auto relative z-10 min-h-0 overflow-hidden">
        {isMobile ? (
          <MobileTabBar
            code={code}
            isHost={isHost}
            user={user}
            socket={socket}
            state={state}
            listenerCount={listenerCount}
            onListenerChange={setListenerCount}
            onReady={handleYouTubeReady}
            playerRef={playerRef}
            onAddToQueue={handleAddToQueue}
            onNext={handleNext}
          />
        ) : (
          <StageBody
            code={code}
            isHost={isHost}
            state={state}
            user={user}
            socket={socket}
            userId={user?.id}
            listenerCount={listenerCount}
            onListenerChange={setListenerCount}
            playerRef={playerRef}
            onReady={handleYouTubeReady}
            handleAddToQueue={handleAddToQueue}
            onNext={handleNext}
          />
        )}
      </main>
    </div>
  );
}
