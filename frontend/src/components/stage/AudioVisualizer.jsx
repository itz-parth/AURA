const BARS = [
  { height: 22, delay: "0s" },
  { height: 32, delay: "0.15s" },
  { height: 18, delay: "0.3s" },
  { height: 36, delay: "0.1s" },
  { height: 26, delay: "0.25s" },
  { height: 30, delay: "0.05s" },
  { height: 20, delay: "0.2s" },
];

export default function AudioVisualizer({ isPlaying, videoId }) {
  const active = Boolean(isPlaying && videoId);

  return (
    <div
      className="flex items-end justify-center gap-1 h-9"
      aria-hidden="true"
    >
      {BARS.map((bar, i) => (
        <span
          key={i}
          className={`w-1 rounded-full bg-gradient-to-t from-aura-pink to-aura-purple transition-opacity duration-300 ${
            active ? "eq-bar opacity-90" : "opacity-20"
          }`}
          style={{
            height: `${bar.height}px`,
            animationDelay: bar.delay,
            transform: active ? undefined : "scaleY(0.3)",
          }}
        />
      ))}
    </div>
  );
}
