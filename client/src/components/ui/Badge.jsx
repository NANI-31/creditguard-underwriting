import { cn } from "@/lib/cn";

const BADGE_VARIANTS = {
  default: "border-stone-200/90 bg-elevated/80 text-ink-muted",
  accent: "border-teal-700/20 bg-teal-50/90 text-accent-strong",
  success: "border-emerald-700/20 bg-emerald-50/90 text-success",
  warning: "border-amber-700/20 bg-amber-50/90 text-warning",
  danger: "border-rose-700/20 bg-rose-50/90 text-danger",
};

export function Badge({ variant = "default", className = "", children }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider",
        BADGE_VARIANTS[variant] || BADGE_VARIANTS.default,
        className,
      )}
    >
      {children}
    </span>
  );
}
