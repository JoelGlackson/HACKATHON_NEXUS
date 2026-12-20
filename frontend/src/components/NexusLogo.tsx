interface NexusLogoProps {
  variant?: "light" | "dark" | "auto";
  compact?: boolean;
}

export function NexusLogo({ variant = "auto", compact = false }: NexusLogoProps) {
  const textColor =
    variant === "light"
      ? "text-white"
      : variant === "dark"
      ? "text-nexus-navy"
      : "text-nexus-navy dark:text-white";
  const subColor =
    variant === "light"
      ? "text-cyan-200/80"
      : "text-nexus-muted dark:text-slate-400";

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-nexus-indigo via-nexus-violet to-nexus-cyan shadow-md shadow-indigo-500/25">
        <svg viewBox="0 0 28 28" className="h-5 w-5" fill="none" aria-hidden="true">
          <path
            d="M7 20V8l14 12V8"
            stroke="white"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="7" cy="8" r="2.2" fill="#22D3EE" />
          <circle cx="21" cy="20" r="2.2" fill="#A5F3FC" />
          <circle cx="21" cy="8" r="1.8" fill="white" />
          <circle cx="7" cy="20" r="1.8" fill="white" />
        </svg>
      </div>
      {!compact && (
        <div className="leading-none">
          <div className={`text-lg font-extrabold tracking-tight ${textColor}`}>
            NEXUS
          </div>
          <div className={`mt-0.5 text-[10px] font-medium uppercase tracking-[0.14em] ${subColor}`}>
            Supply Chain AI
          </div>
        </div>
      )}
    </div>
  );
}
