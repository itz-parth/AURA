import { io } from "socket.io-client";

let socket = null;

export function initSocket(token) {
  if (socket) {
    socket.auth = { token };
    if (!socket.connected) socket.connect();
    return socket;
  }

  socket = io(import.meta.env.VITE_SOCKET_URL || "http://localhost:8000", {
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
