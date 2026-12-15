import { io } from "socket.io-client";

let socket = null;

export function initSocket(token) {
  if (socket) {
    socket.auth = { token };
    if (!socket.connected) socket.connect();
    return socket;
  }

  const defaultSocketUrl = import.meta.env.PROD
    ? "https://aura-n3yr.onrender.com"
    : "http://localhost:8000";

  socket = io(import.meta.env.VITE_SOCKET_URL || defaultSocketUrl, {
    autoConnect: false,
    transports: ["websocket", "polling"],
    auth: { token },
  });

  socket.connect();
  return socket;
}

export function getSocket() {
  return socket;
}

export function disconnectSocket() {
  if (socket) {
    socket.disconnect();
    socket = null;
  }
}

export default socket;
