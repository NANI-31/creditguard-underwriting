import { cn } from "@/lib/cn";

const BADGE_VARIANTS = {
  default: "border-slate-200 bg-slate-100 text-slate-700",
  accent: "border-blue-200 bg-blue-50 text-blue-700",
  success: "border-emerald-200 bg-emerald-50 text-emerald-700",
  warning: "border-amber-200 bg-amber-50 text-amber-700",
  danger: "border-rose-200 bg-rose-50 text-rose-700",
};

export function Badge({ variant = "default", className = "", children }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide",
        BADGE_VARIANTS[variant] || BADGE_VARIANTS.default,
        className,
      )}
    >
      {children}
    </span>
  );
}
