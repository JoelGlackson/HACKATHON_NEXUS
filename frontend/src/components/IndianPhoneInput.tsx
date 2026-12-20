import { extractLocal10Digits, isValidIndianMobile, toE164India } from "@/utils/india";

interface IndianPhoneInputProps {
  value: string;
  onChange: (e164: string) => void;
  placeholder?: string;
  error?: string;
  disabled?: boolean;
}

export function IndianPhoneInput({
  value,
  onChange,
  placeholder = "98765 43210",
  error,
  disabled,
}: IndianPhoneInputProps) {
  const localDigits = extractLocal10Digits(value);
  const invalidFormat = localDigits.length > 0 && localDigits.length === 10 && !isValidIndianMobile(localDigits);

  return (
    <div>
      <div className="flex overflow-hidden rounded-xl border border-slate-200 bg-white transition focus-within:border-nexus-indigo focus-within:ring-2 focus-within:ring-nexus-indigo/20 dark:border-slate-700 dark:bg-slate-900/70">
        <span className="inline-flex shrink-0 items-center gap-1.5 border-r border-slate-200 bg-slate-50 px-3 text-xs font-semibold text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
          <span aria-hidden="true">IN</span>
          <span>+91</span>
        </span>
        <input
          type="tel"
          inputMode="numeric"
          maxLength={10}
          disabled={disabled}
          value={localDigits}
          onChange={(e) => {
            const digits = e.target.value.replace(/\D/g, "").slice(0, 10);
            onChange(digits ? toE164India(digits) : "");
          }}
          placeholder={placeholder}
          className="w-full bg-transparent px-3 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none dark:text-slate-100"
        />
      </div>
      {(error || invalidFormat) && (
        <p className="mt-1 text-[11px] text-nexus-danger">
          {error || "Enter a valid 10-digit Indian mobile number starting with 6–9."}
        </p>
      )}
    </div>
  );
}
