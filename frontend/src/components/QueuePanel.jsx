import { useState, useRef, useEffect } from "react";
import { Search, Music, Plus, X, ListMusic, Loader2, Sparkles } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { request } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { getSafeThumbnailUrl } from "../utils/youtube";
import TrackRow from "./common/TrackRow";

export default function QueuePanel({
  _roomCode,
  isHost,
  queue = [],
  nowPlaying,
  onAddToQueue,
}) {
  const { token } = useAuth();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [showSearch, setShowSearch] = useState(false);
  const searchInputRef = useRef(null);

  useEffect(() => {
    if (showSearch) {
      const timer = setTimeout(() => searchInputRef.current?.focus(), 80);
      return () => clearTimeout(timer);
    }
  }, [showSearch]);

  async function searchMusic() {
    const trimmed = query.trim();
    if (!trimmed) return;
    setLoading(true);
    setHasSearched(true);
    setError(null);
    try {
      const res = await request(
        `/music/search?q=${encodeURIComponent(trimmed)}`,
        { token }
      );
      if (!res.ok) {
        let detail = null;
        try {
          const body = await res.json();
          detail = body?.detail;
        } catch {
          // ignore non-JSON error body
        }
        setResults([]);
        setError(
          typeof detail === "string" && detail.trim()
            ? detail
            : "Couldn't find that track"
        );
        return;
      }
      const data = await res.json();
      setResults(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error(err);
      setResults([]);
      setError("Couldn't find that track");
    } finally {
      setLoading(false);
    }
  }

  function toggleSearch() {
    setShowSearch((prev) => {
      if (prev) {
        setQuery("");
        setResults([]);
        setError(null);
        setHasSearched(false);
      }
      return !prev;
    });
  }

  function addToQueue(track) {
    if (!isHost) return;
    onAddToQueue(track);
    setResults([]);
    setQuery("");
    setError(null);
    setHasSearched(false);
    setShowSearch(false);
  }

  return (
    <div className="flex flex-col h-full min-h-0 overflow-hidden p-4 gap-3.5">
      {/* Header */}
      <div className="flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-aura-pink/25 to-aura-purple/20 border border-aura-pink/25 flex items-center justify-center text-aura-pink shrink-0 shadow-[0_0_15px_rgba(245,44,155,0.15)]">
            <ListMusic className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-white tracking-tight">
                Up Next
              </h2>
              {queue.length > 0 && (
                <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded-full bg-white/10 text-white/80 tabular-nums">
                  {queue.length}
                </span>
              )}
            </div>
            <p className="text-[11px] text-white/45 truncate">
              {queue.length === 0
                ? "No tracks queued"
                : `${queue.length} track${queue.length !== 1 ? "s" : ""} waiting`}
            </p>
          </div>
        </div>

        {isHost && (
          <button
            type="button"
            onClick={toggleSearch}
            aria-label={showSearch ? "Close track search" : "Add track to queue"}
            title={showSearch ? "Close search" : "Add track"}
            className={`w-8 h-8 rounded-xl flex items-center justify-center transition-all duration-200 cursor-pointer shrink-0 ${
              showSearch
                ? "bg-aura-pink text-white shadow-[0_0_18px_rgba(245,44,155,0.45)] rotate-0"
                : "bg-white/6 hover:bg-white/12 text-white/80 hover:text-white border border-white/10 hover:border-white/20"
            }`}
          >
            {showSearch ? (
              <X className="w-4 h-4" />
            ) : (
              <Plus className="w-4 h-4" />
            )}
          </button>
        )}
      </div>

      {/* Now Playing Card */}
      <AnimatePresence initial={false}>
        {nowPlaying && (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.2 }}
            className="shrink-0 relative overflow-hidden flex items-center gap-3 p-2.5 rounded-2xl bg-gradient-to-r from-aura-pink/14 via-aura-purple/10 to-white/4 border border-aura-pink/25 shadow-[0_4px_20px_rgba(245,44,155,0.08)]"
          >
            <div className="w-10 h-10 rounded-xl overflow-hidden shrink-0 bg-white/5 border border-white/10 flex items-center justify-center">
              {getSafeThumbnailUrl(nowPlaying.thumbnail) ? (
                <img
                  src={getSafeThumbnailUrl(nowPlaying.thumbnail)}
                  alt={nowPlaying.title}
                  className="w-full h-full object-cover"
                />
              ) : (
                <Music className="w-4 h-4 text-aura-pink/70" />
              )}
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1.5 mb-0.5">
                <span className="relative flex h-1.5 w-1.5">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-aura-pink opacity-75" />
                  <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-aura-pink" />
                </span>
                <span className="text-[9px] font-bold uppercase tracking-wider text-aura-pink">
                  Now Playing
                </span>
              </div>
              <div className="text-xs font-semibold text-white truncate">
                {nowPlaying.title}
              </div>
              <div className="text-[11px] text-white/50 truncate">
                {nowPlaying.artist}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Search Drawer */}
      <AnimatePresence mode="wait">
        {showSearch ? (
          <motion.div
            key="search-panel"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 8 }}
            transition={{ duration: 0.18 }}
            className="flex-1 flex flex-col gap-3 min-h-0 overflow-hidden"
          >
            <div className="relative shrink-0 flex items-center">
              <Search className="absolute left-3 w-3.5 h-3.5 text-white/40 pointer-events-none" />
              <input
                ref={searchInputRef}
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setError(null);
                  if (hasSearched) setHasSearched(false);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter") searchMusic();
                  if (e.key === "Escape") toggleSearch();
                }}
                placeholder="Search songs or paste a YouTube link…"
                className="w-full bg-white/5 border border-white/12 rounded-xl pl-8.5 pr-20 py-2 text-white placeholder:text-white/35 text-xs focus:outline-none focus:border-aura-pink/60 focus:ring-2 focus:ring-aura-pink/25 transition-all"
              />
              <button
                type="button"
                onClick={searchMusic}
                disabled={loading || !query.trim()}
                className="absolute right-1.5 bg-aura-pink/90 hover:bg-aura-pink disabled:opacity-40 disabled:hover:bg-aura-pink/90 text-white px-2.5 py-1 rounded-lg text-[11px] font-semibold transition flex items-center gap-1 cursor-pointer disabled:cursor-not-allowed"
              >
                {loading ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                  "Search"
                )}
              </button>
            </div>

            <div className="flex-1 overflow-y-auto pr-0.5 space-y-1.5 scrollbar-hide min-h-0">
              {loading && (
                <div className="space-y-2 py-1">
                  {[0, 1, 2].map((n) => (
                    <div
                      key={n}
                      className="flex items-center gap-2.5 p-2.5 rounded-xl bg-white/5 border border-white/5 animate-pulse"
                    >
                      <div className="w-8 h-8 rounded-lg bg-white/10 shrink-0" />
                      <div className="flex-1 space-y-1.5">
                        <div className="h-2.5 bg-white/10 rounded w-3/4" />
                        <div className="h-2 bg-white/5 rounded w-1/2" />
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {!loading && results.length > 0 && (
                <>
                  <p className="text-[10px] font-medium uppercase tracking-wider text-white/40 px-1 pb-0.5">
                    Tap to add to queue
                  </p>
                  {results.map((t, i) => (
                    <motion.div
                      key={`${t.videoId}-${i}`}
                      initial={{ opacity: 0, y: 6 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: i * 0.03 }}
                    >
                      <TrackRow track={t} onSelect={addToQueue} />
                    </motion.div>
                  ))}
                </>
              )}

              {!loading && error && (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <X className="w-5 h-5 text-aura-pink/50 mb-2" />
                  <p className="text-xs font-medium text-white/60">
                    {error}
                  </p>
                  <p className="text-[11px] text-white/35 mt-0.5">
                    Check the link or try another search
                  </p>
                </div>
              )}

              {!loading && hasSearched && !error && results.length === 0 && (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Search className="w-5 h-5 text-white/20 mb-2" />
                  <p className="text-xs font-medium text-white/60">
                    No matching tracks
                  </p>
                  <p className="text-[11px] text-white/35 mt-0.5">
                    Try another title, artist, or link
                  </p>
                </div>
              )}

              {!loading && !error && !hasSearched && results.length === 0 && (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Sparkles className="w-5 h-5 text-aura-pink/40 mb-2" />
                  <p className="text-[11px] text-white/45">
                    Search songs or paste a YouTube link to queue next
                  </p>
                </div>
              )}
            </div>
          </motion.div>
        ) : queue.length === 0 ? (
          /* Empty State */
          <motion.div
            key="empty-queue"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex-1 flex flex-col items-center justify-center text-center min-h-0 px-3"
          >
            <div className="relative mb-3.5">
              <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-aura-pink/15 to-aura-purple/15 border border-aura-pink/20 flex items-center justify-center text-aura-pink">
                <Music className="w-5 h-5" />
              </div>
              {!isHost && (
                <span className="absolute -inset-1 rounded-2xl border border-aura-pink/20 animate-pulse pointer-events-none" />
              )}
            </div>

            {isHost ? (
              <>
                <p className="text-xs font-bold text-white mb-1">
                  Your queue is empty
                </p>
                <p className="text-[11px] text-white/45 mb-4 max-w-[190px] leading-relaxed">
                  Line up tracks to keep the room playing seamlessly
                </p>
                <button
                  type="button"
                  onClick={() => setShowSearch(true)}
                  className="btn-gradient px-3.5 py-2 rounded-xl text-xs font-semibold text-white flex items-center gap-1.5 cursor-pointer"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Add a track
                </button>
              </>
            ) : (
              <>
                <p className="text-xs font-bold text-white mb-1">
                  Waiting for host…
                </p>
                <p className="text-[11px] text-white/45 max-w-[190px] leading-relaxed">
                  The host controls what plays next in this room
                </p>
              </>
            )}
          </motion.div>
        ) : (
          /* Queue List */
          <motion.div
            key="queue-list"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex-1 overflow-y-auto pr-0.5 space-y-2 scrollbar-hide min-h-0"
          >
            <AnimatePresence initial={false}>
              {queue.map((t, i) => (
                <motion.div
                  key={`${t.videoId}-${i}`}
                  layout
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, x: -12 }}
                  transition={{ duration: 0.2 }}
                >
                  <TrackRow track={t} index={i} />
                </motion.div>
              ))}
            </AnimatePresence>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
