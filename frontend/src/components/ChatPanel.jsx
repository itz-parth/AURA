import { useRef, useEffect } from "react";
import { Users2, MessageSquare, Crown, Headphones } from "lucide-react";
import { useChatSocket } from "../hooks/useChatSocket";
import ChatMessage from "./chat/ChatMessage";
import ChatInput from "./chat/ChatInput";

const AVATAR_COLORS = [
  "var(--color-aura-pink)",
  "var(--color-aura-purple)",
  "var(--color-aura-cyan)",
];

export default function ChatPanel({
  roomCode,
  user,
  socket,
  listenerCount,
  onListenerChange,
  isHost,
}) {
  const username = user?.username || localStorage.getItem("aura_username") || "";
  const messagesEndRef = useRef(null);

  const listenerColor =
    AVATAR_COLORS[(username.length || 0) % AVATAR_COLORS.length];

  const { messages, input, setInput, sendMessage } = useChatSocket({
    socket,
    roomCode,
    username,
    onListenerChange,
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const count = listenerCount || 1;
  const displayName = username || "You";
  const initial = displayName.charAt(0).toUpperCase();

  return (
    <div className="flex flex-col h-full min-h-0 overflow-hidden p-4 gap-3.5">
      {/* Header */}
      <div className="flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-aura-cyan/25 to-aura-purple/20 border border-aura-cyan/25 flex items-center justify-center text-aura-cyan shrink-0 shadow-[0_0_15px_rgba(85,217,245,0.15)]">
            <Users2 className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h2 className="text-sm font-bold text-white tracking-tight truncate">
              Room Chat
            </h2>
            <p className="text-[11px] text-white/45 truncate">
              Listening together
            </p>
          </div>
        </div>

        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium bg-white/6 text-white/85 px-2.5 py-1 rounded-full border border-white/10 shrink-0 tabular-nums">
          <span className="relative flex h-1.5 w-1.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-aura-cyan opacity-75" />
            <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-aura-cyan" />
          </span>
          {count} {count === 1 ? "listener" : "listeners"}
        </span>
      </div>

      {/* Current User Strip */}
      <div className="shrink-0 flex items-center justify-between gap-2.5 px-3 py-2 rounded-2xl bg-white/4 border border-white/8">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className="w-7 h-7 rounded-full flex items-center justify-center text-white font-bold text-xs border border-white/25 shrink-0 shadow-sm"
            style={{ backgroundColor: listenerColor }}
          >
            {initial}
          </div>
          <div className="min-w-0">
            <div className="text-xs font-semibold text-white truncate">
              {displayName}
            </div>
            <div className="flex items-center gap-1 text-[10px] text-white/40">
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  socket?.connected ? "bg-emerald-400" : "bg-amber-400 animate-pulse"
                }`}
              />
              {socket?.connected ? "Connected" : "Connecting…"}
            </div>
          </div>
        </div>

        {isHost ? (
          <span className="inline-flex items-center gap-1 text-[10px] font-semibold bg-aura-pink/15 text-aura-pink px-2 py-0.5 rounded-full border border-aura-pink/25 shrink-0">
            <Crown className="w-2.5 h-2.5" />
            Host
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 text-[10px] font-medium bg-white/6 text-white/60 px-2 py-0.5 rounded-full border border-white/10 shrink-0">
            <Headphones className="w-2.5 h-2.5" />
            Listener
          </span>
        )}
      </div>

      {/* Messages Feed */}
      <div className="flex-1 flex flex-col min-h-0 overflow-hidden">
        <div className="flex-1 overflow-y-auto space-y-2.5 pr-1 min-h-0 scrollbar-hide">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center px-4">
              <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-aura-cyan/15 to-aura-purple/15 border border-aura-cyan/20 flex items-center justify-center text-aura-cyan mb-3">
                <MessageSquare className="w-5 h-5" />
              </div>
              <p className="text-xs font-bold text-white mb-1">
                No messages yet
              </p>
              <p className="text-[11px] text-white/45 max-w-[190px] leading-relaxed">
                Drop a message to vibe with everyone in the room
              </p>
            </div>
          ) : (
            messages.map((msg, i) => (
              <ChatMessage
                key={i}
                msg={msg}
                index={i}
                username={username}
                listenerColor={listenerColor}
              />
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="shrink-0 pt-1">
          <ChatInput
            input={input}
            setInput={setInput}
            sendMessage={sendMessage}
            connected={socket?.connected}
          />
        </div>
      </div>
    </div>
  );
}
