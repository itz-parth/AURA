import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  Loader2,
  LockKeyhole,
  Mail,
  UserRound,
} from "lucide-react";
import { request } from "../services/api";
import AuthPage from "../components/AuthPage";

export default function Signup() {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await request("/auth/register", {
        method: "POST",
        body: { username, email, password },
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Registration failed");
      navigate("/login", { state: { registered: true } });
    } catch (err) {
      setError(
        err.message || "We couldn't create your account. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthPage>
      <div className="mb-6 space-y-1.5">
        <p className="text-[11px] font-semibold uppercase tracking-widest text-aura-cyan">
          Join the frequency
        </p>
        <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
          Find your frequency.
        </h2>
        <p className="text-xs text-white/50 leading-relaxed">
          Your next favorite song is better with friends listening along.
        </p>
      </div>

      {error && (
        <div
          className="flex items-start gap-2 p-3 mb-4 rounded-xl border border-red-400/25 bg-red-500/10 text-red-200 text-xs"
          role="alert"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-red-400" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="space-y-1.5">
          <label
            htmlFor="signup-username"
            className="block text-xs font-medium text-white/75"
          >
            Username
          </label>
          <div className="flex items-center gap-2.5 h-11 px-3.5 rounded-xl bg-white/5 border border-white/10 focus-within:border-aura-pink/60 focus-within:ring-2 focus-within:ring-aura-pink/20 transition-all">
            <UserRound className="w-4 h-4 text-white/40 shrink-0" />
            <input
              id="signup-username"
              name="username"
              autoComplete="username"
              placeholder="Choose a username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              className="flex-1 min-w-0 bg-transparent text-sm text-white placeholder:text-white/30 focus:outline-none"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="signup-email"
            className="block text-xs font-medium text-white/75"
          >
            Email
          </label>
          <div className="flex items-center gap-2.5 h-11 px-3.5 rounded-xl bg-white/5 border border-white/10 focus-within:border-aura-pink/60 focus-within:ring-2 focus-within:ring-aura-pink/20 transition-all">
            <Mail className="w-4 h-4 text-white/40 shrink-0" />
            <input
              id="signup-email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="flex-1 min-w-0 bg-transparent text-sm text-white placeholder:text-white/30 focus:outline-none"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="signup-password"
            className="block text-xs font-medium text-white/75"
          >
            Password
          </label>
          <div className="flex items-center gap-2.5 h-11 px-3.5 rounded-xl bg-white/5 border border-white/10 focus-within:border-aura-pink/60 focus-within:ring-2 focus-within:ring-aura-pink/20 transition-all">
            <LockKeyhole className="w-4 h-4 text-white/40 shrink-0" />
            <input
              id="signup-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              placeholder="Create a password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="flex-1 min-w-0 bg-transparent text-sm text-white placeholder:text-white/30 focus:outline-none"
            />
            <button
              type="button"
              onClick={() => setShowPassword((v) => !v)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="text-white/40 hover:text-white transition-colors cursor-pointer"
            >
              {showPassword ? (
                <EyeOff className="w-4 h-4" />
              ) : (
                <Eye className="w-4 h-4" />
              )}
            </button>
          </div>
          <p className="text-[11px] text-white/35">
            Use a password you&apos;ll remember. You can change it later.
          </p>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="btn-gradient w-full h-11 rounded-xl text-sm font-semibold text-white flex items-center justify-center gap-2 disabled:opacity-60 cursor-pointer"
        >
          <span>{loading ? "Creating account…" : "Create account"}</span>
          {loading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <ArrowRight className="w-4 h-4" />
          )}
        </button>
      </form>

      <p className="mt-6 text-center text-xs text-white/45">
        Already have an account?{" "}
        <Link
          to="/login"
          className="text-aura-purple hover:text-white font-semibold inline-flex items-center gap-1 transition-colors"
        >
          Head back in <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </p>
    </AuthPage>
  );
}
