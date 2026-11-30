import { Radio, Headphones } from "lucide-react";

export default function AuthPage({ children }) {
  return (
    <main
      className="min-h-screen bg-[#070812] text-white grid grid-cols-1 lg:grid-cols-2"
      style={{
        backgroundImage:
          "radial-gradient(55% 45% at 15% 15%, rgba(245,44,155,0.14), transparent 70%), radial-gradient(45% 40% at 85% 85%, rgba(85,217,245,0.10), transparent 70%)",
      }}
    >
      {/* Left Brand Panel (Desktop) */}
      <section
        className="hidden lg:flex flex-col justify-between p-12 border-r border-white/8 relative overflow-hidden"
        aria-label="AURA listening lounge"
      >
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-aura-pink to-aura-purple flex items-center justify-center shadow-[0_0_18px_rgba(245,44,155,0.35)]">
            <Radio className="w-4.5 h-4.5 text-white" />
          </div>
          <span className="font-bold tracking-[0.22em] text-base">AURA</span>
        </div>

        <div className="max-w-md space-y-6">
          <div className="relative h-56 rounded-2xl overflow-hidden border border-white/10">
            <img
              src="/nexus/hero-stage.webp"
              alt="AURA live room"
              decoding="async"
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#070812] via-[#070812]/25 to-transparent" />
            <div className="absolute bottom-3.5 left-4 right-4 flex items-center justify-between">
              <span className="text-xs font-semibold text-white">
                Shared Rooms · Real-Time Sync
              </span>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-400/15 border border-emerald-400/30 text-[10px] font-semibold text-emerald-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                Live
              </span>
            </div>
          </div>

          <div className="space-y-3">
            <h1 className="text-4xl font-bold tracking-tight leading-[1.08]">
              Your music.{" "}
              <span className="text-gradient">Your people.</span>{" "}
              Your frequency.
            </h1>
            <p className="text-sm text-white/55 leading-relaxed">
              Create a room, queue tracks together, and stay in sync with
              friends from anywhere.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs text-white/35">
          <Headphones className="w-3.5 h-3.5" />
          <span>Made for the moments between songs</span>
        </div>
      </section>

      {/* Right Form Panel */}
      <section className="flex flex-col items-center justify-center p-6 sm:p-10">
        <div className="lg:hidden flex items-center gap-2.5 mb-8">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-aura-pink to-aura-purple flex items-center justify-center shadow-[0_0_16px_rgba(245,44,155,0.35)]">
            <Radio className="w-4 h-4 text-white" />
          </div>
          <span className="font-bold tracking-[0.22em] text-sm">AURA</span>
        </div>

        <div className="w-full max-w-[420px] rounded-2xl bg-[#0e1022]/90 border border-white/10 p-6 sm:p-8 shadow-2xl">
          {children}
        </div>

        <p className="mt-5 text-[11px] text-white/30 text-center">
          By continuing, you agree to AURA&apos;s terms and privacy policy.
        </p>
      </section>
    </main>
  );
}
