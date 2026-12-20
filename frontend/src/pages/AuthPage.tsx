import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertCircle,
  ArrowRight,
  BarChart3,
  Boxes,
  CheckCircle2,
  Cpu,
  Eye,
  EyeOff,
  Handshake,
  KeyRound,
  Loader2,
  MailCheck,
  Navigation,
  Radar,
  Route,
  Sparkles,
  Truck,
  Warehouse,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { z } from "zod";

import { NexusLogo } from "@/components/NexusLogo";
import { SupplyChainIllustration } from "@/components/SupplyChainIllustration";
import { useAuth } from "@/context/AuthContext";
import { extractApiError } from "@/services/api";
import { authService } from "@/services/authService";

type AuthMode = "login" | "register" | "forgot" | "reset" | "verify";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required."),
});

const registerSchema = z
  .object({
    full_name: z.string().min(2, "Full name must be at least 2 characters."),
    email: z.string().email("Enter a valid email address."),
    company_name: z.string().optional(),
    phone: z.string().optional(),
    password: z.string().min(8, "Password must be at least 8 characters."),
    confirm_password: z.string().min(8, "Confirm your password."),
    request_employee_access: z.boolean().optional(),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

const forgotSchema = z.object({
  email: z.string().email("Enter a valid email address."),
});

const resetSchema = z
  .object({
    token: z.string().min(10, "Paste a valid reset token."),
    new_password: z.string().min(8, "New password must be at least 8 characters."),
    confirm_password: z.string().min(8, "Confirm your new password."),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

const verifySchema = z.object({
  token: z.string().min(10, "Paste a valid verification token."),
});

const SOLUTIONS = [
  { icon: Truck, label: "Shipment tracking" },
  { icon: Boxes, label: "Inventory intelligence" },
  { icon: Handshake, label: "Supplier management" },
  { icon: Warehouse, label: "Smart warehouse management" },
  { icon: Sparkles, label: "AI-powered predictions" },
  { icon: Route, label: "Route optimization" },
];

const TECH_HIGHLIGHTS = [
  { icon: Cpu, label: "Artificial Intelligence" },
  { icon: BarChart3, label: "Predictive Analytics" },
  { icon: Radar, label: "Real-Time Visibility" },
  { icon: Navigation, label: "Smart Logistics" },
];

const DEMO_USERS = [
  { role: "JOEL Glackson · Super Admin", email: "admin@nexus-demo.local" },
  { role: "USHA · Operations Admin", email: "ops@nexus-demo.local" },
  { role: "MANASA · Warehouse Mgr", email: "warehouse@nexus-demo.local" },
  { role: "HARISH · Logistics Mgr", email: "logistics@nexus-demo.local" },
  { role: "ARJUN · Procurement Mgr", email: "procurement@nexus-demo.local" },
  { role: "PRIYA · Employee", email: "employee@nexus-demo.local" },
  { role: "RAHUL · Customer", email: "rahul@nexus-demo.local" },
  { role: "ANANYA · Customer", email: "ananya@nexus-demo.local" },
  { role: "KIRAN · Customer + Employee", email: "kiran@nexus-demo.local" },
];

export function AuthPage({ initialMode = "login" }: { initialMode?: AuthMode }) {
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [showPassword, setShowPassword] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [devTokenHint, setDevTokenHint] = useState<{ label: string; token: string; target: AuthMode } | null>(null);
  const [showDemoList, setShowDemoList] = useState(false);

  const { login, register: registerUser, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  useEffect(() => {
    setMode(initialMode);
    setErrorMsg(null);
    setSuccessMsg(null);
  }, [initialMode]);

  useEffect(() => {
    if (isAuthenticated && mode !== "verify") {
      const from = (location.state as { from?: { pathname?: string } })?.from?.pathname || "/dashboard";
      navigate(from, { replace: true });
    }
  }, [isAuthenticated, mode, navigate, location.state]);

  const urlToken = searchParams.get("token") || "";

  const loginForm = useForm<z.infer<typeof loginSchema>>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const registerForm = useForm<z.infer<typeof registerSchema>>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: "",
      email: "",
      company_name: "",
      phone: "",
      password: "",
      confirm_password: "",
      request_employee_access: false,
    },
  });

  const forgotForm = useForm<z.infer<typeof forgotSchema>>({
    resolver: zodResolver(forgotSchema),
    defaultValues: { email: "" },
  });

  const resetForm = useForm<z.infer<typeof resetSchema>>({
    resolver: zodResolver(resetSchema),
    defaultValues: { token: urlToken, new_password: "", confirm_password: "" },
  });

  const verifyForm = useForm<z.infer<typeof verifySchema>>({
    resolver: zodResolver(verifySchema),
    defaultValues: { token: urlToken },
  });

  const switchMode = (next: AuthMode) => {
    setMode(next);
    setErrorMsg(null);
    setSuccessMsg(null);
  };

  const handleLogin = async (values: z.infer<typeof loginSchema>) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      await login(values);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setErrorMsg(extractApiError(err, "Invalid email or password."));
    }
  };

  const handleRegister = async (values: z.infer<typeof registerSchema>) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    setDevTokenHint(null);
    try {
      const res = await registerUser(values);
      if (res.dev_verification_token) {
        setDevTokenHint({
          label: "Dev Email Verification Token",
          token: res.dev_verification_token,
          target: "verify",
        });
        verifyForm.setValue("token", res.dev_verification_token);
        setSuccessMsg(res.message || "Account created! Verify your email with the dev token below.");
      } else {
        navigate("/dashboard", { replace: true });
      }
    } catch (err) {
      setErrorMsg(extractApiError(err, "Registration failed. Check your details and try again."));
    }
  };

  const handleForgot = async (values: z.infer<typeof forgotSchema>) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    setDevTokenHint(null);
    try {
      const res = await authService.forgotPassword(values.email);
      setSuccessMsg(res.message);
      if (res.dev_reset_token) {
        resetForm.setValue("token", res.dev_reset_token);
        setDevTokenHint({
          label: "Dev Password Reset Token",
          token: res.dev_reset_token,
          target: "reset",
        });
      }
    } catch (err) {
      setErrorMsg(extractApiError(err));
    }
  };

  const handleReset = async (values: z.infer<typeof resetSchema>) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const res = await authService.resetPassword(values);
      setSuccessMsg(res.message);
      setDevTokenHint(null);
      resetForm.reset();
      setTimeout(() => switchMode("login"), 1200);
    } catch (err) {
      setErrorMsg(extractApiError(err, "Could not reset password."));
    }
  };

  const handleVerify = async (values: z.infer<typeof verifySchema>) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const res = await authService.verifyEmail(values.token);
      setSuccessMsg(res.message);
      setDevTokenHint(null);
    } catch (err) {
      setErrorMsg(extractApiError(err, "Verification token is invalid or expired."));
    }
  };

  return (
    <div className="grid min-h-screen grid-cols-1 bg-nexus-bg dark:bg-[#070C1A] lg:grid-cols-12">
      {/* LEFT PANEL — About NEXUS */}
      <section className="relative flex flex-col justify-between overflow-hidden bg-gradient-to-br from-[#0B1437] via-nexus-navy to-[#1E1B4B] px-7 py-9 text-white sm:px-10 lg:col-span-7 lg:px-14 lg:py-11">
        {/* Subtle ambient glows */}
        <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-nexus-cyan/15 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-28 -left-16 h-80 w-80 rounded-full bg-nexus-violet/20 blur-3xl" />

        <div className="relative z-10 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <NexusLogo variant="light" />
            <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-400/30 bg-cyan-400/10 px-3 py-1 text-[11px] font-semibold tracking-wide text-cyan-200">
              <span className="h-1.5 w-1.5 rounded-full bg-cyan-300" />
              AI Control Tower Platform
            </span>
          </div>

          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-300">
              Connecting Every Link. Predicting Every Move.
            </p>
            <h1 className="mt-2.5 text-2xl font-extrabold leading-tight tracking-tight sm:text-3xl xl:text-[34px]">
              Intelligent Supply Chain Operations, Unified in Real Time.
            </h1>
            <div className="mt-3.5 space-y-2.5 text-[13.5px] leading-relaxed text-slate-300">
              <p>
                NEXUS is an intelligent supply chain management platform that transforms traditional logistics
                operations into a connected, data-driven ecosystem.
              </p>
              <p>
                We bring customers, employees, suppliers, warehouses and transportation operations together in one
                unified platform. By combining artificial intelligence, predictive analytics and real-time tracking,
                NEXUS helps businesses anticipate disruptions, optimize inventory, improve delivery performance and
                make smarter operational decisions.
              </p>
            </div>
          </div>

          <SupplyChainIllustration />

          {/* Who We Are / Mission / Vision */}
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-cyan-300">Who We Are</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                A unified enterprise supply chain platform built to connect paper distribution stakeholders, shipments,
                warehouses, and predictive intelligence.
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-indigo-300">Our Mission</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                To simplify supply chain complexity through intelligent technology, automation and connected operations.
              </p>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-violet-300">Our Vision</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                To build a smarter, more transparent and sustainable supply chain.
              </p>
            </div>
          </div>

          {/* Solutions */}
          <div>
            <h3 className="mb-2.5 text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">
              Our Solutions
            </h3>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {SOLUTIONS.map(({ icon: Icon, label }) => (
                <div
                  key={label}
                  className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs font-medium text-slate-200"
                >
                  <Icon className="h-3.5 w-3.5 shrink-0 text-cyan-300" />
                  <span>{label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Technology Highlights */}
        <div className="relative z-10 mt-6 flex flex-wrap items-center gap-2 border-t border-white/10 pt-4">
          {TECH_HIGHLIGHTS.map(({ icon: Icon, label }) => (
            <span
              key={label}
              className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.06] px-3 py-1 text-[11px] font-medium text-slate-200"
            >
              <Icon className="h-3 w-3 text-nexus-cyan" />
              {label}
            </span>
          ))}
        </div>
      </section>

      {/* RIGHT PANEL — Authentication */}
      <section className="flex flex-col items-center justify-center px-6 py-10 sm:px-10 lg:col-span-5 lg:px-12">
        <div className="w-full max-w-md">
          {/* Tabs for primary flows */}
          {(mode === "login" || mode === "register") && (
            <div className="mb-6 grid grid-cols-2 gap-1 rounded-xl border border-slate-200 bg-slate-100/80 p-1 dark:border-slate-800 dark:bg-slate-900">
              <button
                type="button"
                onClick={() => switchMode("login")}
                className={`rounded-lg py-2 text-sm font-semibold transition ${
                  mode === "login"
                    ? "bg-white text-nexus-navy shadow-sm dark:bg-slate-800 dark:text-white"
                    : "text-nexus-muted hover:text-nexus-text dark:hover:text-slate-200"
                }`}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => switchMode("register")}
                className={`rounded-lg py-2 text-sm font-semibold transition ${
                  mode === "register"
                    ? "bg-white text-nexus-navy shadow-sm dark:bg-slate-800 dark:text-white"
                    : "text-nexus-muted hover:text-nexus-text dark:hover:text-slate-200"
                }`}
              >
                Create Account
              </button>
            </div>
          )}

          <div className="nexus-card p-6 sm:p-7">
            <AnimatePresence mode="wait">
              <motion.div
                key={mode}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                transition={{ duration: 0.18 }}
              >
                {errorMsg && (
                  <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{errorMsg}</span>
                  </div>
                )}

                {successMsg && (
                  <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{successMsg}</span>
                  </div>
                )}

                {devTokenHint && (
                  <div className="mb-4 rounded-xl border border-indigo-200 bg-indigo-50/80 p-3 text-xs dark:border-indigo-500/30 dark:bg-indigo-500/10">
                    <div className="font-semibold text-indigo-800 dark:text-indigo-200">
                      {devTokenHint.label} (Local Dev Mode)
                    </div>
                    <p className="mt-1 break-all font-mono text-[11px] text-indigo-700 dark:text-indigo-300">
                      {devTokenHint.token}
                    </p>
                    <button
                      type="button"
                      onClick={() => switchMode(devTokenHint.target)}
                      className="mt-2 font-semibold text-nexus-indigo hover:underline"
                    >
                      Proceed to {devTokenHint.target === "verify" ? "Verify Email" : "Reset Password"} →
                    </button>
                  </div>
                )}

                {/* LOGIN FORM */}
                {mode === "login" && (
                  <form onSubmit={loginForm.handleSubmit(handleLogin)} className="space-y-4">
                    <div>
                      <h2 className="text-xl font-bold tracking-tight text-nexus-navy dark:text-white">
                        Welcome back
                      </h2>
                      <p className="mt-1 text-xs text-nexus-muted dark:text-slate-400">
                        Sign in to access your NEXUS supply chain workspace.
                      </p>
                    </div>

                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                        Email Address
                      </label>
                      <input
                        type="email"
                        autoComplete="email"
                        placeholder="you@company.com"
                        className="nexus-input"
                        {...loginForm.register("email")}
                      />
                      {loginForm.formState.errors.email && (
                        <p className="mt-1 text-xs text-nexus-danger">
                          {loginForm.formState.errors.email.message}
                        </p>
                      )}
                    </div>

                    <div>
                      <div className="mb-1.5 flex items-center justify-between">
                        <label className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Password
                        </label>
                        <button
                          type="button"
                          onClick={() => switchMode("forgot")}
                          className="text-xs font-medium text-nexus-indigo hover:underline"
                        >
                          Forgot password?
                        </button>
                      </div>
                      <div className="relative">
                        <input
                          type={showPassword ? "text" : "password"}
                          autoComplete="current-password"
                          placeholder="Enter your password"
                          className="nexus-input pr-10"
                          {...loginForm.register("password")}
                        />
                        <button
                          type="button"
                          aria-label={showPassword ? "Hide password" : "Show password"}
                          onClick={() => setShowPassword((v) => !v)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                        >
                          {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                        </button>
                      </div>
                      {loginForm.formState.errors.password && (
                        <p className="mt-1 text-xs text-nexus-danger">
                          {loginForm.formState.errors.password.message}
                        </p>
                      )}
                    </div>

                    <button
                      type="submit"
                      disabled={loginForm.formState.isSubmitting}
                      className="nexus-btn-primary w-full"
                    >
                      {loginForm.formState.isSubmitting ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <ArrowRight className="h-4 w-4" />
                      )}
                      Sign In to NEXUS
                    </button>

                    <div className="flex items-center justify-between pt-1 text-xs text-nexus-muted">
                      <button
                        type="button"
                        onClick={() => switchMode("verify")}
                        className="hover:text-nexus-indigo hover:underline"
                      >
                        Verify email token
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowDemoList((v) => !v)}
                        className="font-medium text-nexus-indigo hover:underline"
                      >
                        {showDemoList ? "Hide demo accounts" : "Local demo accounts"}
                      </button>
                    </div>

                    {showDemoList && (
                      <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-900/60">
                        <div className="mb-1.5 flex items-center justify-between text-[11px] font-semibold text-slate-600 dark:text-slate-300">
                          <span>Sample Seeded Accounts (Dev Only)</span>
                          <span className="font-mono text-[10px] text-slate-500">NexusDemo!2026</span>
                        </div>
                        <div className="space-y-1">
                          {DEMO_USERS.map((u) => (
                            <button
                              key={u.email}
                              type="button"
                              onClick={() => {
                                loginForm.setValue("email", u.email);
                                loginForm.setValue("password", "NexusDemo!2026");
                              }}
                              className="flex w-full items-center justify-between rounded-lg px-2 py-1 text-left text-[11px] transition hover:bg-white dark:hover:bg-slate-800"
                            >
                              <span className="font-semibold text-slate-700 dark:text-slate-200">{u.role}</span>
                              <span className="font-mono text-[10px] text-slate-500">{u.email}</span>
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </form>
                )}

                {/* REGISTER FORM */}
                {mode === "register" && (
                  <form onSubmit={registerForm.handleSubmit(handleRegister)} className="space-y-3.5">
                    <div>
                      <h2 className="text-xl font-bold tracking-tight text-nexus-navy dark:text-white">
                        Create your account
                      </h2>
                      <p className="mt-1 text-xs text-nexus-muted dark:text-slate-400">
                        Public sign-ups create a Customer account. Employee access requires administrator approval.
                      </p>
                    </div>

                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Full Name
                        </label>
                        <input
                          type="text"
                          placeholder="Jane Doe"
                          className="nexus-input"
                          {...registerForm.register("full_name")}
                        />
                        {registerForm.formState.errors.full_name && (
                          <p className="mt-1 text-[11px] text-nexus-danger">
                            {registerForm.formState.errors.full_name.message}
                          </p>
                        )}
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Company (Optional)
                        </label>
                        <input
                          type="text"
                          placeholder="Acme Print"
                          className="nexus-input"
                          {...registerForm.register("company_name")}
                        />
                      </div>
                    </div>

                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Email Address
                        </label>
                        <input
                          type="email"
                          placeholder="you@company.com"
                          className="nexus-input"
                          {...registerForm.register("email")}
                        />
                        {registerForm.formState.errors.email && (
                          <p className="mt-1 text-[11px] text-nexus-danger">
                            {registerForm.formState.errors.email.message}
                          </p>
                        )}
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Mobile (+91, Optional)
                        </label>
                        <input
                          type="tel"
                          placeholder="+91 98765 43210"
                          className="nexus-input"
                          {...registerForm.register("phone")}
                        />
                      </div>
                    </div>

                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Password
                        </label>
                        <div className="relative">
                          <input
                            type={showPassword ? "text" : "password"}
                            placeholder="Min 8 chars"
                            className="nexus-input pr-9"
                            {...registerForm.register("password")}
                          />
                          <button
                            type="button"
                            onClick={() => setShowPassword((v) => !v)}
                            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400"
                          >
                            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                          </button>
                        </div>
                        {registerForm.formState.errors.password && (
                          <p className="mt-1 text-[11px] text-nexus-danger">
                            {registerForm.formState.errors.password.message}
                          </p>
                        )}
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                          Confirm Password
                        </label>
                        <input
                          type={showPassword ? "text" : "password"}
                          placeholder="Repeat password"
                          className="nexus-input"
                          {...registerForm.register("confirm_password")}
                        />
                        {registerForm.formState.errors.confirm_password && (
                          <p className="mt-1 text-[11px] text-nexus-danger">
                            {registerForm.formState.errors.confirm_password.message}
                          </p>
                        )}
                      </div>
                    </div>

                    <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50/80 p-3 dark:border-slate-700 dark:bg-slate-900/50">
                      <input
                        type="checkbox"
                        className="mt-0.5 h-4 w-4 rounded border-slate-300 text-nexus-indigo focus:ring-nexus-indigo"
                        {...registerForm.register("request_employee_access")}
                      />
                      <span className="text-[11px] leading-snug text-slate-600 dark:text-slate-300">
                        <strong className="font-semibold text-slate-800 dark:text-white">
                          Also request Employee access
                        </strong>
                        <br />
                        An administrator must approve staff permissions before they are activated.
                      </span>
                    </label>

                    <button
                      type="submit"
                      disabled={registerForm.formState.isSubmitting}
                      className="nexus-btn-primary w-full"
                    >
                      {registerForm.formState.isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                      Create Customer Account
                    </button>
                  </form>
                )}

                {/* FORGOT PASSWORD */}
                {mode === "forgot" && (
                  <form onSubmit={forgotForm.handleSubmit(handleForgot)} className="space-y-4">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-nexus-indigo dark:bg-indigo-500/15">
                        <KeyRound className="h-5 w-5" />
                      </div>
                      <div>
                        <h2 className="text-lg font-bold text-nexus-navy dark:text-white">Forgot password</h2>
                        <p className="text-xs text-nexus-muted">We'll generate a single-use reset token.</p>
                      </div>
                    </div>

                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                        Account Email
                      </label>
                      <input
                        type="email"
                        placeholder="you@company.com"
                        className="nexus-input"
                        {...forgotForm.register("email")}
                      />
                      {forgotForm.formState.errors.email && (
                        <p className="mt-1 text-xs text-nexus-danger">{forgotForm.formState.errors.email.message}</p>
                      )}
                    </div>

                    <button type="submit" disabled={forgotForm.formState.isSubmitting} className="nexus-btn-primary w-full">
                      {forgotForm.formState.isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                      Send Reset Instructions
                    </button>

                    <div className="flex justify-between text-xs">
                      <button type="button" onClick={() => switchMode("login")} className="text-nexus-muted hover:text-nexus-indigo">
                        ← Back to Sign In
                      </button>
                      <button type="button" onClick={() => switchMode("reset")} className="font-medium text-nexus-indigo hover:underline">
                        Have a token?
                      </button>
                    </div>
                  </form>
                )}

                {/* RESET PASSWORD */}
                {mode === "reset" && (
                  <form onSubmit={resetForm.handleSubmit(handleReset)} className="space-y-4">
                    <div>
                      <h2 className="text-lg font-bold text-nexus-navy dark:text-white">Reset password</h2>
                      <p className="text-xs text-nexus-muted">Enter your reset token and choose a strong new password.</p>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Reset Token</label>
                      <input type="text" className="nexus-input font-mono text-xs" {...resetForm.register("token")} />
                      {resetForm.formState.errors.token && (
                        <p className="mt-1 text-xs text-nexus-danger">{resetForm.formState.errors.token.message}</p>
                      )}
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">New Password</label>
                      <input type="password" className="nexus-input" {...resetForm.register("new_password")} />
                      {resetForm.formState.errors.new_password && (
                        <p className="mt-1 text-xs text-nexus-danger">{resetForm.formState.errors.new_password.message}</p>
                      )}
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Confirm Password</label>
                      <input type="password" className="nexus-input" {...resetForm.register("confirm_password")} />
                      {resetForm.formState.errors.confirm_password && (
                        <p className="mt-1 text-xs text-nexus-danger">{resetForm.formState.errors.confirm_password.message}</p>
                      )}
                    </div>
                    <button type="submit" disabled={resetForm.formState.isSubmitting} className="nexus-btn-primary w-full">
                      {resetForm.formState.isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                      Update Password
                    </button>
                    <button type="button" onClick={() => switchMode("login")} className="block w-full text-center text-xs text-nexus-muted hover:text-nexus-indigo">
                      ← Back to Sign In
                    </button>
                  </form>
                )}

                {/* VERIFY EMAIL */}
                {mode === "verify" && (
                  <form onSubmit={verifyForm.handleSubmit(handleVerify)} className="space-y-4">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-nexus-success dark:bg-emerald-500/15">
                        <MailCheck className="h-5 w-5" />
                      </div>
                      <div>
                        <h2 className="text-lg font-bold text-nexus-navy dark:text-white">Verify email</h2>
                        <p className="text-xs text-nexus-muted">Confirm your email using the verification token.</p>
                      </div>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">
                        Verification Token
                      </label>
                      <input
                        type="text"
                        placeholder="Paste token from email"
                        className="nexus-input font-mono text-xs"
                        {...verifyForm.register("token")}
                      />
                      {verifyForm.formState.errors.token && (
                        <p className="mt-1 text-xs text-nexus-danger">{verifyForm.formState.errors.token.message}</p>
                      )}
                    </div>
                    <button type="submit" disabled={verifyForm.formState.isSubmitting} className="nexus-btn-primary w-full">
                      {verifyForm.formState.isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                      Verify Email Address
                    </button>
                    <div className="text-center text-xs">
                      <Link to="/dashboard" className="font-medium text-nexus-indigo hover:underline">
                        Continue to Dashboard →
                      </Link>
                      <span className="mx-2 text-slate-300">|</span>
                      <button type="button" onClick={() => switchMode("login")} className="text-nexus-muted hover:text-nexus-indigo">
                        Sign In
                      </button>
                    </div>
                  </form>
                )}
              </motion.div>
            </AnimatePresence>
          </div>

          <p className="mt-5 text-center text-[11px] text-nexus-muted dark:text-slate-500">
            Protected with JWT Authentication & Server-Side RBAC · NEXUS v1.0
          </p>
        </div>
      </section>
    </div>
  );
}
