import { useState } from "react";
import { Radio, Users2, Copy, Check, LogOut } from "lucide-react";

export default function StageHeader({
  code,
  connected,
  listenerCount,
  handleCopyCode,
  handleLeave,
  showLeaveConfirm,
}) {
  const [copied, setCopied] = useState(false);

  const onCopy = () => {
    handleCopyCode();
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <header className="sticky top-0 z-40 border-b border-white/8 bg-[#070812]/85 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-5 lg:px-8 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-aura-pink to-aura-purple flex items-center justify-center shadow-[0_0_16px_rgba(245,44,155,0.35)] shrink-0">
            <Radio className="w-4 h-4 text-white" />
          </div>
          <div className="min-w-0">
            <h1 className="text-sm font-bold text-white tracking-tight leading-tight">
              AURA Stage
            </h1>
            <p className="text-[11px] text-white/45 truncate">Room #{code}</p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <div className="hidden md:flex items-center gap-3 bg-white/5 border border-white/10 rounded-full px-3.5 py-1.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium">
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  connected ? "bg-emerald-400" : "bg-amber-400 animate-pulse"
                }`}
              />
              <span className={connected ? "text-white/85" : "text-white/50"}>
                {connected ? "Live" : "Reconnecting"}
              </span>
            </div>
            <div className="w-px h-3.5 bg-white/10" />
            <div className="flex items-center gap-1 text-[11px] text-white/70 tabular-nums">
              <Users2 className="w-3.5 h-3.5 text-aura-cyan" />
              <span>{listenerCount}</span>
            </div>
          </div>

          <button
            type="button"
            onClick={onCopy}
            className="inline-flex items-center gap-1.5 bg-white/5 hover:bg-white/10 text-white/85 hover:text-white px-3 py-1.5 rounded-xl text-xs font-medium transition-colors border border-white/10 cursor-pointer tabular-nums"
            title="Copy room code"
          >
            {copied ? (
              <Check className="w-3.5 h-3.5 text-emerald-400" />
            ) : (
              <Copy className="w-3.5 h-3.5 text-white/50" />
            )}
            <span>{copied ? "Copied" : code}</span>
          </button>

          <button
            type="button"
            onClick={handleLeave}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium transition-colors cursor-pointer ${
              showLeaveConfirm
                ? "bg-red-500 hover:bg-red-600 text-white"
                : "bg-white/5 hover:bg-white/10 text-white/75 hover:text-white border border-white/10"
            }`}
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>{showLeaveConfirm ? "Confirm leave" : "Leave"}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
