import { useEffect, useId, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  FlaskConical,
  Loader2,
  LockKeyhole,
  X,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { api, type AuthResponse } from "../api/client";
import { TactileButton } from "./MotionPrimitives";
import { QuirkMascot, type QuirkExpression } from "./QuirkMascot";
import { QuirkoLogo } from "./QuirkoLogo";

export type AuthMode = "signin" | "signup";

interface AuthDialogProps {
  mode: AuthMode | null;
  onChangeMode: (mode: AuthMode) => void;
  onClose: () => void;
  onAuthenticated: (session: AuthResponse, options?: { isDemo?: boolean }) => Promise<void>;
}

interface FieldErrors {
  name?: string;
  email?: string;
  password?: string;
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function AuthDialog({
  mode,
  onChangeMode,
  onClose,
  onAuthenticated,
}: AuthDialogProps) {
  const titleId = useId();
  const nameErrorId = useId();
  const emailErrorId = useId();
  const passwordErrorId = useId();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [demoBusy, setDemoBusy] = useState(false);
  const [succeeded, setSucceeded] = useState(false);

  const isAnyBusy = busy || demoBusy;

  useEffect(() => {
    setFieldErrors({});
    setServerError(null);
    setShowPassword(false);
  }, [mode]);

  useEffect(() => {
    if (!mode) return;
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape" && !isAnyBusy) {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [mode, isAnyBusy, onClose]);

  if (!mode) return null;

  const isSignup = mode === "signup";
  const hasAnyError =
    Boolean(serverError) ||
    Boolean(fieldErrors.name) ||
    Boolean(fieldErrors.email) ||
    Boolean(fieldErrors.password);

  const mascotExpression: QuirkExpression = succeeded
    ? "celebrating"
    : hasAnyError
      ? "encouraging"
      : isSignup
        ? "excited"
        : "curious";

  function validateForm(): FieldErrors {
    const next: FieldErrors = {};
    const trimmedName = name.trim();
    const trimmedEmail = email.trim();

    if (isSignup) {
      if (trimmedName.length < 2) {
        next.name = "Enter at least 2 characters for your name.";
      } else if (trimmedName.length > 60) {
        next.name = "Keep your display name under 60 characters.";
      }
    }

    if (!trimmedEmail) {
      next.email = "Enter your email address.";
    } else if (!EMAIL_PATTERN.test(trimmedEmail)) {
      next.email = "Enter a valid email address (e.g. you@example.com).";
    }

    if (!password) {
      next.password = "Enter your password.";
    } else if (isSignup && password.length < 8) {
      next.password = "Password must be at least 8 characters long.";
    }

    return next;
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (isAnyBusy) return;

    const validation = validateForm();
    setFieldErrors(validation);
    setServerError(null);

    if (Object.keys(validation).length > 0) {
      return;
    }

    setBusy(true);
    try {
      const session = isSignup
        ? await api.signup({
            display_name: name.trim(),
            email: email.trim(),
            password,
          })
        : await api.signin({
            email: email.trim(),
            password,
          });
      setSucceeded(true);
      await onAuthenticated(session);
    } catch (err) {
      setServerError(
        err instanceof Error
          ? err.message
          : "We couldn't complete that right now. Please try again."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleDemoEntry() {
    if (isAnyBusy) return;
    setDemoBusy(true);
    setServerError(null);
    setFieldErrors({});
    try {
      const session = await api.demoSignin();
      setSucceeded(true);
      await onAuthenticated(session, { isDemo: true });
    } catch (err) {
      setServerError(
        err instanceof Error
          ? err.message
          : "Unable to open the interactive demo. Check that the backend API is running."
      );
    } finally {
      setDemoBusy(false);
    }
  }

  return (
    <AnimatePresence>
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-[#17182B]/65 p-3 sm:p-6 overflow-y-auto"
        onMouseDown={(event) => {
          if (event.target === event.currentTarget && !isAnyBusy) {
            onClose();
          }
        }}
      >
        <motion.section
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
          initial={{ opacity: 0, y: 14, scale: 0.985 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 10, scale: 0.985 }}
          transition={{ duration: 0.2, ease: "easeOut" }}
          className="my-auto w-full max-w-4xl overflow-hidden rounded-[2rem] border border-[#E5E0D5] bg-white shadow-2xl grid grid-cols-1 lg:grid-cols-[0.92fr_1.08fr]"
        >
          {/* Left Brand Story Panel — Midnight Navy */}
          <div className="bg-[#17182B] text-white p-6 sm:p-8 lg:p-10 flex flex-col justify-between gap-6">
            <div>
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <QuirkoLogo size={36} />
                  <div>
                    <span className="font-display text-lg font-extrabold tracking-tight text-white">
                      quirko
                    </span>
                    <p className="text-[11px] text-[#BEB3FF]">Learn weird. Remember better.</p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={onClose}
                  disabled={isAnyBusy}
                  aria-label="Close authentication modal"
                  className="lg:hidden rounded-xl p-2 text-[#BEB3FF] hover:bg-white/10 hover:text-white disabled:opacity-50"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <div className="mt-7 flex items-center gap-4">
                <div className="rounded-2xl bg-[#232542] border border-white/10 p-2 shrink-0">
                  <QuirkMascot
                    expression={mascotExpression}
                    prop={isSignup ? "book" : "none"}
                    size={84}
                    animateOnMount={false}
                  />
                </div>
                <div>
                  <span className="inline-flex items-center rounded-full bg-[#FFB45D]/15 px-2.5 py-0.5 text-[11px] font-bold text-[#FFB45D]">
                    {isSignup ? "New Study Space" : "Your Study Companion"}
                  </span>
                  <h2
                    id={titleId}
                    className="mt-2 font-display text-xl sm:text-2xl font-extrabold leading-snug text-[#FFF2D9]"
                  >
                    {isSignup
                      ? "Your next learning adventure starts here."
                      : "Welcome back. Ready to make something stick?"}
                  </h2>
                </div>
              </div>
            </div>

            <div className="hidden lg:block space-y-3 border-t border-white/10 pt-6">
              <p className="text-xs font-bold uppercase tracking-wider text-[#BEB3FF]">
                Inside your workspace
              </p>
              <ul className="space-y-2.5 text-xs text-[#E7E4F8]">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-[#70D6B2] shrink-0 mt-0.5" />
                  <span>
                    Six adaptive teaching formats tuned to what actually sticks for you.
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="h-4 w-4 text-[#FFB45D] shrink-0 mt-0.5" />
                  <span>
                    Learning Debugger that untangles confused concepts instead of just marking wrong.
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <LockKeyhole className="h-4 w-4 text-[#9B8CFF] shrink-0 mt-0.5" />
                  <span>
                    Private, isolated study spaces with FSRS spaced-repetition tracking.
                  </span>
                </li>
              </ul>
            </div>
          </div>

          {/* Right Form & Demo Entry Panel */}
          <div className="p-6 sm:p-8 lg:p-10 flex flex-col justify-between gap-6 bg-white">
            <div>
              <div className="flex items-center justify-between gap-3">
                <div
                  role="tablist"
                  aria-label="Authentication mode"
                  className="inline-flex rounded-xl bg-[#F6F5F2] p-1 border border-[#E6E2D8]"
                >
                  <button
                    type="button"
                    role="tab"
                    aria-selected={!isSignup}
                    disabled={isAnyBusy}
                    onClick={() => onChangeMode("signin")}
                    className={`rounded-lg px-4 py-1.5 text-xs font-bold transition cursor-pointer ${
                      !isSignup
                        ? "bg-white text-[#17182B] shadow-xs"
                        : "text-[#5D5B6C] hover:text-[#17182B]"
                    }`}
                  >
                    Log in
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={isSignup}
                    disabled={isAnyBusy}
                    onClick={() => onChangeMode("signup")}
                    className={`rounded-lg px-4 py-1.5 text-xs font-bold transition cursor-pointer ${
                      isSignup
                        ? "bg-white text-[#17182B] shadow-xs"
                        : "text-[#5D5B6C] hover:text-[#17182B]"
                    }`}
                  >
                    Create account
                  </button>
                </div>

                <button
                  type="button"
                  onClick={onClose}
                  disabled={isAnyBusy}
                  aria-label="Close authentication modal"
                  className="hidden lg:inline-flex rounded-xl p-2 text-[#5D5B6C] hover:bg-[#F6F5F2] hover:text-[#17182B] disabled:opacity-50 cursor-pointer"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <form onSubmit={(e) => void handleSubmit(e)} noValidate className="mt-6 space-y-4">
                {isSignup && (
                  <div>
                    <label
                      htmlFor="auth-display-name"
                      className="block text-xs font-bold text-[#25243A]"
                    >
                      Your name
                    </label>
                    <input
                      id="auth-display-name"
                      type="text"
                      autoComplete="name"
                      disabled={isAnyBusy}
                      value={name}
                      aria-invalid={Boolean(fieldErrors.name)}
                      aria-describedby={fieldErrors.name ? nameErrorId : undefined}
                      onChange={(e) => {
                        setName(e.target.value);
                        if (fieldErrors.name) {
                          setFieldErrors((prev) => ({ ...prev, name: undefined }));
                        }
                      }}
                      placeholder="What should Quirk call you?"
                      className={`mt-1.5 w-full rounded-xl border bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586] transition focus:bg-white focus:outline-none ${
                        fieldErrors.name
                          ? "border-[#D85A4A] focus:border-[#D85A4A]"
                          : "border-[#DFDDD4] focus:border-[#9B8CFF]"
                      }`}
                    />
                    {fieldErrors.name && (
                      <p id={nameErrorId} className="mt-1 text-xs font-medium text-[#B33A2B]">
                        {fieldErrors.name}
                      </p>
                    )}
                  </div>
                )}

                <div>
                  <label htmlFor="auth-email" className="block text-xs font-bold text-[#25243A]">
                    Email
                  </label>
                  <input
                    id="auth-email"
                    type="email"
                    autoComplete="email"
                    disabled={isAnyBusy}
                    value={email}
                    aria-invalid={Boolean(fieldErrors.email)}
                    aria-describedby={fieldErrors.email ? emailErrorId : undefined}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (fieldErrors.email) {
                        setFieldErrors((prev) => ({ ...prev, email: undefined }));
                      }
                    }}
                    placeholder="you@example.com"
                    className={`mt-1.5 w-full rounded-xl border bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586] transition focus:bg-white focus:outline-none ${
                      fieldErrors.email
                        ? "border-[#D85A4A] focus:border-[#D85A4A]"
                        : "border-[#DFDDD4] focus:border-[#9B8CFF]"
                    }`}
                  />
                  {fieldErrors.email && (
                    <p id={emailErrorId} className="mt-1 text-xs font-medium text-[#B33A2B]">
                      {fieldErrors.email}
                    </p>
                  )}
                </div>

                <div>
                  <div className="flex items-center justify-between">
                    <label
                      htmlFor="auth-password"
                      className="block text-xs font-bold text-[#25243A]"
                    >
                      Password
                    </label>
                    {isSignup && (
                      <span className="text-[11px] font-medium text-[#5D5B6C]">
                        Minimum 8 characters
                      </span>
                    )}
                  </div>
                  <div className="relative mt-1.5">
                    <input
                      id="auth-password"
                      type={showPassword ? "text" : "password"}
                      autoComplete={isSignup ? "new-password" : "current-password"}
                      disabled={isAnyBusy}
                      value={password}
                      aria-invalid={Boolean(fieldErrors.password)}
                      aria-describedby={fieldErrors.password ? passwordErrorId : undefined}
                      onChange={(e) => {
                        setPassword(e.target.value);
                        if (fieldErrors.password) {
                          setFieldErrors((prev) => ({ ...prev, password: undefined }));
                        }
                      }}
                      placeholder={isSignup ? "Create a password" : "Enter your password"}
                      className={`w-full rounded-xl border bg-[#FAF9F6] pl-3.5 pr-11 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586] transition focus:bg-white focus:outline-none ${
                        fieldErrors.password
                          ? "border-[#D85A4A] focus:border-[#D85A4A]"
                          : "border-[#DFDDD4] focus:border-[#9B8CFF]"
                      }`}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((prev) => !prev)}
                      aria-label={showPassword ? "Hide password" : "Show password"}
                      aria-pressed={showPassword}
                      className="absolute inset-y-0 right-1.5 my-auto flex h-8 w-8 items-center justify-center rounded-lg text-[#5D5B6C] hover:bg-[#ECEAE3] hover:text-[#17182B] cursor-pointer"
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4" aria-hidden="true" />
                      ) : (
                        <Eye className="h-4 w-4" aria-hidden="true" />
                      )}
                    </button>
                  </div>
                  {fieldErrors.password && (
                    <p id={passwordErrorId} className="mt-1 text-xs font-medium text-[#B33A2B]">
                      {fieldErrors.password}
                    </p>
                  )}
                </div>

                {serverError && (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 rounded-xl border border-[#F4B4A7] bg-[#FDECE8] px-3.5 py-3 text-xs font-medium text-[#B33A2B]"
                  >
                    <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
                    <span>{serverError}</span>
                  </div>
                )}

                <TactileButton
                  type="submit"
                  disabled={isAnyBusy}
                  className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[#17182B] px-4 py-3 text-sm font-extrabold text-white shadow-sm transition hover:bg-[#272947] disabled:opacity-60"
                >
                  {busy ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                      <span>{isSignup ? "Creating your space…" : "Signing you in…"}</span>
                    </>
                  ) : (
                    <>
                      <span>{isSignup ? "Create learning space" : "Log in to Quirko"}</span>
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </>
                  )}
                </TactileButton>
              </form>
            </div>

            {/* Distinct Interactive Demo Entry */}
            <div className="space-y-4">
              <div className="relative flex items-center">
                <div className="flex-grow border-t border-[#E6E2D8]" />
                <span className="mx-3 shrink-0 text-[11px] font-bold uppercase tracking-wider text-[#5D5B6C]">
                  or try without signing up
                </span>
                <div className="flex-grow border-t border-[#E6E2D8]" />
              </div>

              <div className="rounded-2xl border-2 border-[#70D6B2]/70 bg-[#FFF2D9]/65 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-0.5">
                  <p className="text-xs font-extrabold text-[#17182B] flex items-center gap-1.5">
                    <FlaskConical className="h-3.5 w-3.5 text-[#12684B]" aria-hidden="true" />
                    Instant Interactive Demo
                  </p>
                  <p className="text-xs text-[#25243A]/85 leading-relaxed">
                    Jump straight into a pre-loaded Computer Networks (OSI Reference Model)
                    workspace. No registration or password needed.
                  </p>
                </div>
                <TactileButton
                  type="button"
                  disabled={isAnyBusy}
                  onClick={() => void handleDemoEntry()}
                  className="shrink-0 inline-flex items-center justify-center gap-1.5 rounded-xl clay-btn-mint px-4 py-2.5 text-xs font-extrabold disabled:opacity-60"
                >
                  {demoBusy ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                      <span>Opening demo…</span>
                    </>
                  ) : (
                    <>
                      <span>Explore Demo</span>
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </>
                  )}
                </TactileButton>
              </div>

              <p className="text-center text-xs text-[#5D5B6C]">
                {isSignup ? "Already have a Quirko account?" : "New to Quirko?"}{" "}
                <button
                  type="button"
                  disabled={isAnyBusy}
                  onClick={() => onChangeMode(isSignup ? "signin" : "signup")}
                  className="font-bold text-[#5846D6] hover:underline cursor-pointer disabled:opacity-50"
                >
                  {isSignup ? "Log in instead" : "Create your learning space"}
                </button>
              </p>
            </div>
          </div>
        </motion.section>
      </div>
    </AnimatePresence>
  );
}
