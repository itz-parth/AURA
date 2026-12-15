import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Radio,
  Plus,
  LogIn,
  LogOut,
  ArrowRight,
  Users,
  Disc3,
  Loader2,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { request } from "../services/api";

const GENRES = ["All", "Pop", "Hip-Hop", "R&B", "Chill", "Indie"];

const TRACKS = [
  { id: 1, title: "Midnight Drive", artist: "Luna Wave", genre: "Chill", image: "/nexus/track-vinyl.webp" },
  { id: 2, title: "Neon Nights", artist: "Synth City", genre: "Pop", image: "/nexus/track-turntable.webp" },
  { id: 3, title: "Velvet Room", artist: "Mira", genre: "R&B", image: "/nexus/track-concert.webp" },
  { id: 4, title: "Cloud Nine", artist: "Skylar", genre: "Hip-Hop", image: "/nexus/track-studio.webp" },
  { id: 5, title: "Echo Chamber", artist: "Vibe Theory", genre: "Indie", image: "/nexus/track-pianist.webp" },
  { id: 6, title: "Starlight", artist: "Orbit", genre: "Pop", image: "/nexus/track-crowd.webp" },
];

const FEATURED_ROOMS = [
  { id: 1, title: "Chill Vibes", subtitle: "Lo-fi beats for late nights", listeners: "12.4K", image: "/nexus/trending-sheet-music.webp" },
  { id: 2, title: "Pop Hits", subtitle: "Today's biggest tracks", listeners: "8.9K", image: "/nexus/trending-microphone.webp" },
  { id: 3, title: "Indie Discoveries", subtitle: "Fresh indie releases", listeners: "5.2K", image: "/nexus/trending-live-stage.webp" },
];

const PULSE = [
  { id: 1, name: "Alex", detail: "Listening to Pop Hits · #8421", avatar: "/nexus/avatar-alex.webp" },
  { id: 2, name: "Sam & Jordan", detail: "Hanging out · #9102", avatar: "/nexus/avatar-sam-jordan.webp" },
  { id: 3, name: "Casey", detail: "Spinning R&B · #3374", avatar: "/nexus/avatar-casey.webp" },
];

export default function Nexus() {
  const navigate = useNavigate();
  const { token, user, refreshAccessToken, logout } = useAuth();

  const [mode, setMode] = useState("create");
  const [roomName, setRoomName] = useState("");
  const [roomCode, setRoomCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [genre, setGenre] = useState("All");

  const filteredTracks =
    genre === "All" ? TRACKS : TRACKS.filter((t) => t.genre === genre);

  const username = user?.username || localStorage.getItem("aura_username") || "Listener";

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (mode === "create") {
      if (!roomName.trim()) {
        setError("Enter a room name to start");
        return;
      }
      setLoading(true);
      try {
        let res = await request("/rooms/", {
          method: "POST",
          body: { name: roomName.trim() },
          token,
        });
        if (res.status === 401) {
          const nextToken = await refreshAccessToken();
          if (nextToken) {
            res = await request("/rooms/", {
              method: "POST",
              body: { name: roomName.trim() },
              token: nextToken,
            });
          }
        }
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Failed to create room");
        navigate(`/stage/${data.code}`);
      } catch (err) {
        setError(err.message || "Failed to create room");
      } finally {
        setLoading(false);
      }
    } else {
      if (!/^\d{6}$/.test(roomCode)) {
        setError("Enter a valid 6-digit room code");
        return;
      }
      setLoading(true);
      try {
        const res = await request(`/rooms/${roomCode}`, { token });
        if (!res.ok) {
          if (res.status === 404) {
            throw new Error("Room not found");
          }
          let detail = "Unable to join room right now. Please try again.";
          try {
            const data = await res.json();
            if (data?.detail) detail = data.detail;
          } catch {
            // Keep default message when response body is not JSON
          }
          throw new Error(detail);
        }
        navigate(`/stage/${roomCode}`);
      } catch (err) {
        setError(err.message || "Unable to join room");
      } finally {
        setLoading(false);
      }
    }
  }

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div
      className="min-h-screen bg-[#070812] text-white"
      style={{
        backgroundImage:
          "radial-gradient(60% 45% at 15% 0%, rgba(245,44,155,0.14), transparent 70%), radial-gradient(50% 40% at 90% 10%, rgba(85,217,245,0.10), transparent 70%)",
      }}
    >
      {/* Minimal Top Bar */}
      <header className="sticky top-0 z-30 border-b border-white/8 bg-[#070812]/85 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-5 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-aura-pink to-aura-purple flex items-center justify-center shadow-[0_0_16px_rgba(245,44,155,0.35)]">
              <Radio className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold tracking-tight text-base">AURA</span>
            <span className="hidden sm:inline-block text-[11px] text-white/40 border-l border-white/10 pl-2.5">
              Nexus
            </span>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/5 border border-white/10">
              <span className="w-5 h-5 rounded-full bg-aura-pink/25 text-aura-pink text-[11px] font-bold flex items-center justify-center">
                {username.charAt(0).toUpperCase()}
              </span>
              <span className="text-xs font-medium text-white/85 max-w-[120px] truncate">
                {username}
              </span>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="p-2 rounded-full bg-white/5 hover:bg-white/10 border border-white/10 text-white/65 hover:text-white transition-colors cursor-pointer"
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-5 py-10 space-y-14">
        {/* Hero + Inline Room Launcher */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-aura-pink/10 border border-aura-pink/25 text-[11px] font-semibold tracking-wide text-aura-pink uppercase">
              <span className="w-1.5 h-1.5 rounded-full bg-aura-pink" />
              Synchronized Listening
            </div>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-[1.08]">
              Music sounds{" "}
              <span className="text-gradient">better together.</span>
            </h1>

            <p className="text-white/60 text-base sm:text-lg max-w-xl leading-relaxed">
              Spin up a shared room in seconds, queue tracks from YouTube Music,
              and stay perfectly in sync with friends.
            </p>

            {/* Inline Create / Join Card */}
            <div className="max-w-md rounded-2xl bg-[#0e1022]/90 border border-white/10 p-4 shadow-xl">
              <div className="grid grid-cols-2 gap-1.5 p-1 rounded-xl bg-white/5 mb-3.5">
                <button
                  type="button"
                  onClick={() => {
                    setMode("create");
                    setError("");
                  }}
                  className={`py-2 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors cursor-pointer ${
                    mode === "create"
                      ? "bg-white/12 text-white"
                      : "text-white/50 hover:text-white"
                  }`}
                >
                  <Plus className="w-3.5 h-3.5" />
                  Create Room
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMode("join");
                    setError("");
                  }}
                  className={`py-2 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors cursor-pointer ${
                    mode === "join"
                      ? "bg-white/12 text-white"
                      : "text-white/50 hover:text-white"
                  }`}
                >
                  <LogIn className="w-3.5 h-3.5" />
                  Join by Code
                </button>
              </div>

              <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-2.5">
                {mode === "create" ? (
                  <input
                    type="text"
                    placeholder="Room name (e.g. Late Night)"
                    value={roomName}
                    onChange={(e) => setRoomName(e.target.value)}
                    className="flex-1 h-11 bg-white/5 border border-white/10 rounded-xl px-3.5 text-sm text-white placeholder:text-white/35 focus:outline-none focus:border-aura-pink/60"
                  />
                ) : (
                  <input
                    type="text"
                    maxLength={6}
                    placeholder="6-digit code"
                    value={roomCode}
                    onChange={(e) => setRoomCode(e.target.value.replace(/\D/g, ""))}
                    className="flex-1 h-11 bg-white/5 border border-white/10 rounded-xl px-3.5 text-sm text-white text-center tracking-widest placeholder:text-white/35 focus:outline-none focus:border-aura-cyan/60"
                  />
                )}
                <button
                  type="submit"
                  disabled={loading}
                  className="btn-gradient h-11 px-5 rounded-xl text-sm font-semibold text-white flex items-center justify-center gap-2 shrink-0 disabled:opacity-60 cursor-pointer"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <>
                      {mode === "create" ? "Start" : "Join"}
                      <ArrowRight className="w-4 h-4" />
                    </>
                  )}
                </button>
              </form>
              {error && <p className="text-red-400 text-xs mt-2">{error}</p>}
            </div>
          </div>

          {/* Lightweight Editorial Bento Visual */}
          <div className="lg:col-span-5 grid grid-cols-2 gap-3">
            <div className="col-span-2 relative h-56 rounded-2xl overflow-hidden border border-white/10 group">
              <img
                src="/nexus/hero-stage.webp"
                alt="Live stage"
                decoding="async"
                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#070812] via-[#070812]/20 to-transparent" />
              <div className="absolute bottom-3.5 left-4 right-4 flex items-center justify-between">
                <div>
                  <p className="text-xs font-bold text-white">SyncStage</p>
                  <p className="text-[11px] text-white/60">Shared queue & live chat</p>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-aura-pink/20 border border-aura-pink/35 text-[10px] font-semibold text-aura-pink">
                  Real-time
                </span>
              </div>
            </div>

            <div className="relative h-36 rounded-2xl overflow-hidden border border-white/10 group">
              <img
                src="/nexus/hero-concert-singer.webp"
                alt="Concert vocals"
                loading="lazy"
                decoding="async"
                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#070812]/80 to-transparent" />
            </div>

            <div className="relative h-36 rounded-2xl overflow-hidden border border-white/10 group">
              <img
                src="/nexus/hero-festival.webp"
                alt="Festival crowd"
                loading="lazy"
                decoding="async"
                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-[#070812]/80 to-transparent" />
            </div>
          </div>
        </section>

        {/* Genre-Filtered Discovery */}
        <section className="space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <Disc3 className="w-5 h-5 text-aura-pink" />
              <h2 className="text-xl font-bold tracking-tight">Discover Vibes</h2>
            </div>

            <div className="flex gap-2 overflow-x-auto scrollbar-hide">
              {GENRES.map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => setGenre(item)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-medium transition-colors whitespace-nowrap cursor-pointer ${
                    genre === item
                      ? "bg-aura-pink text-white"
                      : "bg-white/5 text-white/60 border border-white/10 hover:text-white"
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
            {filteredTracks.map((track) => (
              <div
                key={track.id}
                className="group rounded-2xl bg-[#0e1022]/80 border border-white/8 p-2.5 hover:border-white/20 hover:-translate-y-1 transition-all duration-200"
              >
                <div className="aspect-square rounded-xl overflow-hidden mb-2.5 bg-white/5">
                  <img
                    src={track.image}
                    alt={track.title}
                    loading="lazy"
                    decoding="async"
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                  />
                </div>
                <p className="text-xs font-semibold text-white truncate">{track.title}</p>
                <p className="text-[11px] text-white/50 truncate">{track.artist}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Featured Rooms & Live Pulse */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 space-y-4">
            <h2 className="text-xl font-bold tracking-tight">On Repeat</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              {FEATURED_ROOMS.map((room) => (
                <div
                  key={room.id}
                  className="rounded-2xl bg-[#0e1022]/80 border border-white/8 p-3 flex flex-col gap-2.5"
                >
                  <div className="relative h-28 rounded-xl overflow-hidden">
                    <img
                      src={room.image}
                      alt={room.title}
                      loading="lazy"
                      decoding="async"
                      className="w-full h-full object-cover"
                    />
                    <span className="absolute bottom-2 left-2 px-2 py-0.5 rounded-full bg-[#070812]/80 text-[10px] font-semibold text-white">
                      {room.listeners} listening
                    </span>
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-white truncate">{room.title}</p>
                    <p className="text-xs text-white/50 truncate">{room.subtitle}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-5 rounded-2xl bg-[#0e1022]/80 border border-white/8 p-5 flex flex-col justify-between gap-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold tracking-tight">Community Pulse</h2>
              <span className="inline-flex items-center gap-1 text-[11px] text-white/40">
                <Users className="w-3.5 h-3.5" />
                Live preview
              </span>
            </div>

            <div className="space-y-2.5">
              {PULSE.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center gap-3 p-2.5 rounded-xl bg-white/4 border border-white/6"
                >
                  <img
                    src={item.avatar}
                    alt={item.name}
                    loading="lazy"
                    decoding="async"
                    className="w-9 h-9 rounded-full object-cover shrink-0"
                  />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-white truncate">{item.name}</p>
                    <p className="text-[11px] text-white/50 truncate">{item.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
