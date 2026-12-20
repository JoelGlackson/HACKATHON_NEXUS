import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle, CheckCircle2, Loader2, MailCheck, Shield } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { RoleBadge, StatusPill } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { extractApiError } from "@/services/api";
import { authService } from "@/services/authService";

const profileSchema = z.object({
  full_name: z.string().min(2, "Full name is required."),
  phone: z.string().optional(),
  company_name: z.string().optional(),
});

const passwordSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password."),
    new_password: z.string().min(8, "New password must be at least 8 characters."),
    confirm_password: z.string().min(8, "Confirm your new password."),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

export function ProfilePage() {
  const { user, setUser, refreshProfile } = useAuth();
  const [notice, setNotice] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const [verifyToken, setVerifyToken] = useState("");
  const [devToken, setDevToken] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  const profileForm = useForm<z.infer<typeof profileSchema>>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: user?.full_name || "",
      phone: user?.phone || "",
      company_name: user?.company_name || "",
    },
  });

  const passwordForm = useForm<z.infer<typeof passwordSchema>>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: "", new_password: "", confirm_password: "" },
  });

  const onSaveProfile = async (values: z.infer<typeof profileSchema>) => {
    setNotice(null);
    try {
      const updated = await authService.updateProfile(values);
      setUser(updated);
      setNotice({ tone: "success", text: "Profile updated successfully." });
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const onChangePassword = async (values: z.infer<typeof passwordSchema>) => {
    setNotice(null);
    try {
      const res = await authService.changePassword(values);
      passwordForm.reset();
      setNotice({ tone: "success", text: res.message });
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const onResendVerification = async () => {
    setNotice(null);
    try {
      const res = await authService.resendVerification();
      setNotice({ tone: "success", text: res.message });
      if (res.dev_verification_token) {
        setDevToken(res.dev_verification_token);
        setVerifyToken(res.dev_verification_token);
      }
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const onVerifyEmail = async () => {
    if (!verifyToken.trim()) return;
    setVerifying(true);
    setNotice(null);
    try {
      const res = await authService.verifyEmail(verifyToken.trim());
      await refreshProfile();
      setDevToken(null);
      setVerifyToken("");
      setNotice({ tone: "success", text: res.message });
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    } finally {
      setVerifying(false);
    }
  };

  if (!user) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">Profile & Security</h1>
        <p className="mt-1 text-xs text-nexus-muted">Manage your personal details, password, email verification, and access permissions.</p>
      </div>

      {notice && (
        <div
          className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-xs font-medium ${
            notice.tone === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300"
              : "border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300"
          }`}
        >
          {notice.tone === "success" ? <CheckCircle2 className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
          {notice.text}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <form onSubmit={profileForm.handleSubmit(onSaveProfile)} className="nexus-card space-y-4 p-6">
            <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Account Details</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Email</label>
                <input type="email" value={user.email} disabled className="nexus-input opacity-70" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Full Name</label>
                <input type="text" className="nexus-input" {...profileForm.register("full_name")} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Phone</label>
                <input type="text" className="nexus-input" {...profileForm.register("phone")} />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Company</label>
                <input type="text" className="nexus-input" {...profileForm.register("company_name")} />
              </div>
            </div>
            <button type="submit" disabled={profileForm.formState.isSubmitting} className="nexus-btn-primary">
              {profileForm.formState.isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Save Changes
            </button>
          </form>

          <form onSubmit={passwordForm.handleSubmit(onChangePassword)} className="nexus-card space-y-4 p-6">
            <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Change Password</h2>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Current Password</label>
              <input type="password" className="nexus-input" {...passwordForm.register("current_password")} />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">New Password</label>
                <input type="password" className="nexus-input" {...passwordForm.register("new_password")} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700 dark:text-slate-300">Confirm New Password</label>
                <input type="password" className="nexus-input" {...passwordForm.register("confirm_password")} />
              </div>
            </div>
            <button type="submit" disabled={passwordForm.formState.isSubmitting} className="nexus-btn-secondary">
              {passwordForm.formState.isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Update Password
            </button>
          </form>
        </div>

        <div className="space-y-6 lg:col-span-5">
          {/* Email verification card */}
          <div className="nexus-card space-y-3 p-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MailCheck className="h-4 w-4 text-nexus-indigo" />
                <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Email Verification</h2>
              </div>
              <StatusPill
                label={user.is_email_verified ? "Verified" : "Unverified"}
                tone={user.is_email_verified ? "success" : "warning"}
              />
            </div>
            {!user.is_email_verified && (
              <div className="space-y-2.5 pt-1">
                <button type="button" onClick={onResendVerification} className="nexus-btn-secondary w-full text-xs">
                  Generate Verification Token
                </button>
                {devToken && (
                  <p className="break-all rounded-lg bg-indigo-50 p-2 font-mono text-[10px] text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300">
                    Dev token: {devToken}
                  </p>
                )}
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Paste verification token"
                    value={verifyToken}
                    onChange={(e) => setVerifyToken(e.target.value)}
                    className="nexus-input text-xs font-mono"
                  />
                  <button
                    type="button"
                    disabled={verifying}
                    onClick={onVerifyEmail}
                    className="nexus-btn-primary shrink-0 text-xs"
                  >
                    {verifying ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : "Verify"}
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* Roles & Effective Permissions */}
          <div className="nexus-card space-y-3 p-6">
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-nexus-indigo" />
              <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Assigned Roles & Permissions</h2>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {user.roles.map((r) => (
                <RoleBadge key={r} code={r} />
              ))}
            </div>
            <div className="max-h-56 overflow-y-auto pt-2">
              <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-nexus-muted">
                Effective Permissions ({user.permissions.length})
              </p>
              <div className="flex flex-wrap gap-1">
                {user.permissions.map((perm) => (
                  <span
                    key={perm}
                    className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                  >
                    {perm}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
