import { useState, useEffect } from "react";

export function useChatSocket({ socket, roomCode, username, onListenerChange }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");

  useEffect(() => {
    socket.on("chat_message", (msg) => {
      setMessages((prev) => [...prev, msg]);
    });

    socket.on("joined", (data) => {
      setMessages((prev) => [
        ...prev,
        {
          user: "System",
          text: `${data.username || data.user_id || "Someone"} joined the room`,
          system: true,
        },
      ]);
    });

    socket.on("listener_count", ({ count }) => {
      if (onListenerChange) {
        onListenerChange(count);
      }
    });

    return () => {
      socket.off("chat_message");
      socket.off("joined");
      socket.off("listener_count");
    };
  }, [socket, roomCode, username, onListenerChange]);

  const sendMessage = () => {
    if (!input.trim()) return;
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
