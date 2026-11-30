import { useState } from "react";
import { Music2, ListMusic, MessageSquare } from "lucide-react";

import StagePlayer from "../StagePlayer";
import QueuePanel from "../QueuePanel";
import ChatPanel from "../ChatPanel";

const TABS = [
  { id: "player", label: "Player", icon: Music2 },
  { id: "queue", label: "Queue", icon: ListMusic },
  { id: "chat", label: "Chat", icon: MessageSquare },
];

export default function MobileTabBar({
  code,
  isHost,
  user,
  socket,
  state,
  listenerCount,
  onListenerChange,
  onReady,
  playerRef,
  onAddToQueue,
  onNext,
}) {
  const [mobileTab, setMobileTab] = useState("player");

  return (
    <div className="flex flex-col h-[calc(100vh-96px)] gap-3">
      <div className="flex-1 min-h-0 relative overflow-hidden">
        <div
          className={`h-full overflow-hidden rounded-2xl bg-[#0e1022]/90 border border-white/8 flex flex-col ${
            mobileTab === "player" ? "" : "hidden"
          }`}
        >
          <StagePlayer
            roomCode={code}
            isHost={isHost}
            nowPlaying={state?.now_playing || null}
            onReady={onReady}
            playerRef={playerRef}
            isPlaying={Boolean(state?.now_playing)}
            elapsedSeconds={state?.elapsed_seconds || 0}
            onNext={onNext}
          />
        </div>

        <div
          className={`h-full overflow-hidden rounded-2xl bg-[#0e1022]/90 border border-white/8 flex flex-col ${
            mobileTab === "queue" ? "" : "hidden"
          }`}
        >
          <QueuePanel
            roomCode={code}
            isHost={isHost}
            queue={state?.queue || []}
            nowPlaying={state?.now_playing || null}
            onAddToQueue={onAddToQueue}
          />
        </div>

        <div
          className={`h-full overflow-hidden rounded-2xl bg-[#0e1022]/90 border border-white/8 flex flex-col ${
            mobileTab === "chat" ? "" : "hidden"
          }`}
        >
          <ChatPanel
            roomCode={code}
            user={user}
            socket={socket}
            listenerCount={listenerCount}
            onListenerChange={onListenerChange}
            isHost={isHost}
          />
        </div>
      </div>

      <div className="shrink-0 grid grid-cols-3 gap-1.5 p-1.5 rounded-2xl bg-[#0e1022]/90 border border-white/8">
        {TABS.map(({ id, label, icon: Icon }) => {
          const active = mobileTab === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => setMobileTab(id)}
              className={`flex items-center justify-center gap-1.5 py-2.5 rounded-xl text-xs transition-colors cursor-pointer ${
                active
                  ? "bg-white/12 text-white font-semibold"
                  : "text-white/50 hover:text-white"
              }`}
            >
              <Icon className={`w-4 h-4 ${active ? "text-aura-pink" : ""}`} />
              <span>{label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
