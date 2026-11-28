import { motion } from "framer-motion";
import { useState, useEffect } from "react";

export default function AudioVisualizer({ isPlaying, videoId }) {
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    const onVisibilityChange = () => setVisible(!document.hidden);
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => document.removeEventListener("visibilitychange", onVisibilityChange);
  }, []);

  if (!isPlaying || !videoId || !visible) {
    return (
      <div className="flex items-center justify-center h-full text-white/30 text-xs">
        No audio
      </div>
    );
  }

  const animate = visible
    ? { scaleY: [0.2, 1, 0.4, 0.8, 0.3, 1, 0.5, 0.2] }
    : {};

  return (
    <div className="flex items-end gap-1 h-full">
      {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
        <motion.div
          key={i}
          animate={animate}
          transition={{
            duration: 0.6,
            repeat: Infinity,
            repeatType: "reverse",
            delay: i * 0.1,
          }}
          className="w-1.5 bg-gradient-to-t from-aura-pink to-aura-purple rounded-sm transition-all"
          style={{ height: `${40 + i * 8}px` }}
        />
      ))}
    </div>
  );
}
