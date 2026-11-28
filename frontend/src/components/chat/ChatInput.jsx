import { Send } from "lucide-react";

export default function ChatInput({ input, setInput, sendMessage, connected }) {
  const canSend = Boolean(input.trim() && connected);

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (canSend) sendMessage();
      }}
      className="pt-2.5 border-t border-white/8"
    >
      <div className="flex items-center gap-1.5 p-1.5 rounded-2xl bg-white/5 border border-white/10 focus-within:border-aura-pink/50 focus-within:ring-2 focus-within:ring-aura-pink/20 transition-all">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={!connected}
          placeholder={connected ? "Message the room…" : "Connecting to chat…"}
          className="flex-1 min-w-0 bg-transparent px-2.5 py-1.5 text-xs text-white placeholder:text-white/35 focus:outline-none disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={!canSend}
          aria-label="Send message"
          className={`w-8 h-8 rounded-xl flex items-center justify-center transition-all shrink-0 ${
            canSend
              ? "bg-aura-pink text-white shadow-[0_0_16px_rgba(245,44,155,0.4)] hover:brightness-110 active:scale-95 cursor-pointer"
              : "bg-white/6 text-white/30 cursor-not-allowed"
          }`}
        >
          <Send className="w-3.5 h-3.5" />
        </button>
      </div>
    </form>
  );
}
