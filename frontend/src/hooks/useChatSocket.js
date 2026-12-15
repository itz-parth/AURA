import { useState, useEffect } from "react";

export function useChatSocket({ socket, roomCode, username }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");

  useEffect(() => {
    if (!socket) return;

    const handleChatMessage = (msg) => {
      if (!msg || typeof msg !== "object") return;
      const safeMsg = { ...msg };
      delete safeMsg.system;
      setMessages((prev) => [...prev, safeMsg]);
    };

    const handleJoined = (data) => {
      setMessages((prev) => [
        ...prev,
        {
          user: "System",
          text: `${data.username || data.user_id || "Someone"} joined the room`,
          system: true,
        },
      ]);
    };

    socket.on("chat_message", handleChatMessage);
    socket.on("joined", handleJoined);

    return () => {
      socket.off("chat_message", handleChatMessage);
      socket.off("joined", handleJoined);
    };
  }, [socket, roomCode, username]);

  const sendMessage = () => {
    if (!socket || !input.trim()) return;
    const message = {
      user: username || "User",
      text: input,
      timestamp: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };
    setMessages((prev) => [...prev, message]);
    setInput("");

    if (socket.connected) {
      socket.emit("chat_message", {
        code: roomCode,
        user: message.user,
        text: message.text,
        timestamp: message.timestamp,
      });
    }
  };

  return { messages, input, setInput, sendMessage };
}
