import QueuePanel from "../QueuePanel";
import StagePlayer from "../StagePlayer";
import ChatPanel from "../ChatPanel";

export default function StageBody({
  code,
  isHost,
  state,
  user,
  socket,
  listenerCount,
  onListenerChange,
  playerRef,
  onReady,
  handleAddToQueue,
  onNext,
}) {
  return (
    <div className="hidden lg:grid grid-cols-[280px_minmax(0,1fr)_320px] gap-4 h-[calc(100vh-104px)] overflow-hidden">
      <div className="flex flex-col h-full min-h-0 overflow-hidden rounded-2xl bg-[#0e1022]/90 border border-white/8">
        <QueuePanel
          roomCode={code}
          isHost={isHost}
          queue={state?.queue || []}
          nowPlaying={state?.now_playing || null}
          onAddToQueue={handleAddToQueue}
        />
      </div>

      <div className="flex flex-col h-full min-h-0 overflow-hidden rounded-2xl bg-[#0e1022]/90 border border-white/8">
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

      <div className="flex flex-col h-full min-h-0 overflow-hidden rounded-2xl bg-[#0e1022]/90 border border-white/8">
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
  );
}
