import { useState } from "react";
import { ArrowRight, BookOpenCheck, Brain, CheckCircle2, Clock3, LockKeyhole, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import { api, type AuthResponse } from "../api/client";
import { QuirkoLogo } from "../components/QuirkoLogo";
import { QuirkMascot } from "../components/QuirkMascot";

interface LandingPageProps {
  onAuthenticated: (session: AuthResponse) => Promise<void>;
}

export function LandingPage({ onAuthenticated }: LandingPageProps) {
  const [mode, setMode] = useState<"signup" | "signin" | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!mode) return;
    setBusy(true);
    setError(null);
    try {
      const session = mode === "signup"
        ? await api.signup({ display_name: name.trim(), email: email.trim(), password })
        : await api.signin({ email: email.trim(), password });
      await onAuthenticated(session);
    } catch (err) {
      setError(err instanceof Error ? err.message : "We couldn't sign you in. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  const features = [
    { icon: Sparkles, title: "Learn your way", text: "Stories, analogies, mnemonics, or clear comparisons—pick what clicks." },
    { icon: Brain, title: "Practice that adapts", text: "Quirko spots tricky concepts and changes how it teaches them." },
    { icon: Clock3, title: "Remember for longer", text: "A gentle review schedule brings back ideas before they fade." },
  ];

  return (
    <div className="min-h-screen bg-[#F8F7F3] text-[#25243A]">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 sm:px-8">
        <a href="#top" className="flex items-center gap-2.5" aria-label="Quirko home">
          <QuirkoLogo size={38} />
          <span className="font-display text-xl font-extrabold tracking-tight text-[#17182B]">quirko</span>
        </a>
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => { setMode("signin"); setError(null); }} className="rounded-xl px-4 py-2.5 text-sm font-bold text-[#4D4960] hover:bg-white">Log in</button>
          <button type="button" onClick={() => { setMode("signup"); setError(null); }} className="rounded-xl bg-[#17182B] px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-[#292B49]">Get started <ArrowRight className="ml-1 inline h-4 w-4" /></button>
        </div>
      </header>

      <main id="top" className="mx-auto max-w-7xl px-5 pb-16 sm:px-8">
        <section className="clay-hero-backdrop relative mt-2 grid overflow-hidden rounded-[2rem] border border-[#ECE8DE] px-6 py-10 sm:px-10 lg:min-h-[500px] lg:grid-cols-[1.1fr_.9fr] lg:items-center lg:px-14 lg:py-14">
          <div className="relative z-10 max-w-2xl py-3">
            <span className="inline-flex items-center gap-2 rounded-full border border-[#EAE3D4] bg-white/80 px-3.5 py-1.5 text-xs font-bold text-[#5846D6]"><Sparkles className="h-3.5 w-3.5" />A little different. A lot more memorable.</span>
            <h1 className="mt-6 font-display text-4xl font-extrabold leading-[1.08] tracking-tight text-[#17182B] sm:text-5xl lg:text-6xl">Make tricky topics <span className="text-[#6C5CE7]">finally click.</span></h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-[#696779] sm:text-lg">Quirko turns your notes into bite-sized lessons, helps you untangle confusing ideas, and brings them back at just the right time.</p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <button type="button" onClick={() => { setMode("signup"); setError(null); }} className="rounded-2xl bg-[#FFB45D] px-5 py-3.5 text-sm font-extrabold text-[#17182B] shadow-[0_4px_0_#DF8E33] transition hover:-translate-y-0.5">Start learning free <ArrowRight className="ml-1 inline h-4 w-4" /></button>
              <span className="text-xs font-medium text-[#777586]">Your own private learning space</span>
            </div>
            <div className="mt-8 flex items-center gap-2 text-xs font-semibold text-[#777586]"><LockKeyhole className="h-3.5 w-3.5 text-[#48AE8A]" />Your account keeps your learning data separate.</div>
          </div>

          <div className="relative mt-8 flex min-h-[300px] items-center justify-center lg:mt-0">
            <div className="absolute h-64 w-64 rounded-full bg-[#FFE5BD]/65 blur-2xl sm:h-80 sm:w-80" />
            <motion.div initial={{ y: 12, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ duration: .5 }} className="relative z-10 flex h-72 w-full max-w-md items-center justify-center rounded-[2rem] border border-white/80 bg-white/70 shadow-[0_24px_60px_-30px_rgba(41,38,74,.3)] backdrop-blur-sm">
              <div className="absolute left-5 top-5 rounded-xl bg-white px-3 py-2 text-xs font-bold text-[#5846D6] shadow-sm"><BookOpenCheck className="mr-1.5 inline h-4 w-4" />Understand, don't cram</div>
              <QuirkMascot expression="excited" prop="book" size={190} />
              <div className="absolute bottom-5 right-5 rounded-xl border border-[#D6F3E8] bg-[#F2FCF8] px-3 py-2 text-xs font-bold text-[#12684B]"><CheckCircle2 className="mr-1.5 inline h-4 w-4" />You've got this!</div>
            </motion.div>
          </div>
        </section>

        <section className="grid gap-4 py-10 md:grid-cols-3">
          {features.map(({ icon: Icon, title, text }) => <article key={title} className="rounded-2xl border border-[#EAE7DF] bg-white p-5 shadow-[0_4px_18px_-14px_rgba(23,24,43,.2)]"><span className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-[#F2EFFF] text-[#6C5CE7]"><Icon className="h-5 w-5" /></span><h2 className="font-display text-base font-extrabold text-[#17182B]">{title}</h2><p className="mt-1.5 text-sm leading-6 text-[#777586]">{text}</p></article>)}
        </section>
      </main>

      {mode && <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#17182B]/45 p-4 backdrop-blur-sm" onMouseDown={(event) => { if (event.target === event.currentTarget) setMode(null); }}>
        <motion.section role="dialog" aria-modal="true" aria-labelledby="auth-title" initial={{ opacity: 0, y: 12, scale: .98 }} animate={{ opacity: 1, y: 0, scale: 1 }} className="w-full max-w-md rounded-3xl border border-[#ECE8DE] bg-[#FFFDFC] p-6 shadow-2xl sm:p-8">
          <div className="mb-6 flex items-start justify-between"><div><div className="mb-4 inline-flex rounded-xl bg-[#F2EFFF] p-2.5 text-[#6C5CE7]"><QuirkoLogo size={30} /></div><h2 id="auth-title" className="font-display text-2xl font-extrabold text-[#17182B]">{mode === "signup" ? "Create your account" : "Welcome back"}</h2><p className="mt-1 text-sm text-[#777586]">{mode === "signup" ? "Your study space, saved and ready whenever you are." : "Pick up right where you left off."}</p></div><button type="button" onClick={() => setMode(null)} aria-label="Close sign in" className="rounded-lg p-2 text-[#777586] hover:bg-[#F2F0EB]">×</button></div>
          <form onSubmit={(event) => void submit(event)} className="space-y-4">
            {mode === "signup" && <label className="block text-sm font-bold text-[#3E3C50]">Name<input required minLength={2} maxLength={60} autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} placeholder="What should we call you?" className="mt-1.5 w-full rounded-xl border border-[#DFDDD4] bg-white px-3.5 py-3 font-normal outline-none transition focus:border-[#9B8CFF]" /></label>}
            <label className="block text-sm font-bold text-[#3E3C50]">Email<input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" className="mt-1.5 w-full rounded-xl border border-[#DFDDD4] bg-white px-3.5 py-3 font-normal outline-none transition focus:border-[#9B8CFF]" /></label>
            <label className="block text-sm font-bold text-[#3E3C50]">Password<input required type="password" minLength={mode === "signup" ? 8 : 1} maxLength={128} autoComplete={mode === "signup" ? "new-password" : "current-password"} value={password} onChange={(event) => setPassword(event.target.value)} placeholder={mode === "signup" ? "At least 8 characters" : "Your password"} className="mt-1.5 w-full rounded-xl border border-[#DFDDD4] bg-white px-3.5 py-3 font-normal outline-none transition focus:border-[#9B8CFF]" /></label>
            {error && <p role="alert" className="rounded-xl border border-[#F4B4A7] bg-[#FDECE8] px-3.5 py-3 text-sm text-[#B33A2B]">{error}</p>}
            <button type="submit" disabled={busy} className="w-full rounded-xl bg-[#17182B] px-4 py-3.5 text-sm font-extrabold text-white transition hover:bg-[#292B49] disabled:cursor-wait disabled:opacity-60">{busy ? "One moment…" : mode === "signup" ? "Create account" : "Log in"} <ArrowRight className="ml-1 inline h-4 w-4" /></button>
          </form>
          <p className="mt-5 text-center text-sm text-[#777586]">{mode === "signup" ? "Already have an account?" : "New to Quirko?"} <button type="button" onClick={() => { setMode(mode === "signup" ? "signin" : "signup"); setError(null); }} className="font-bold text-[#5846D6] hover:underline">{mode === "signup" ? "Log in" : "Create an account"}</button></p>
        </motion.section>
      </div>}
    </div>
  );
}
