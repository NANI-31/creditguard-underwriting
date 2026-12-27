import { cn } from "@/lib/cn";

const VARIANT_CLASSES = {
  primary:
    "bg-accent text-white shadow-xs hover:bg-accent-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/30",
  secondary:
    "border border-stone-200/90 bg-surface text-ink shadow-2xs hover:border-teal-700/40 hover:bg-elevated/50 hover:text-accent-strong",
  subtle:
    "border border-stone-200/90 bg-elevated/60 text-ink-muted hover:border-stone-300 hover:bg-elevated hover:text-ink",
  danger: "border border-rose-200 bg-rose-50 text-danger hover:bg-rose-100",
  ghost: "text-ink-muted hover:bg-elevated hover:text-ink",
};

const SIZE_CLASSES = {
  xs: "rounded-lg px-2.5 py-1 text-xs",
  sm: "rounded-lg px-3.5 py-1.5 text-sm",
  md: "rounded-lg px-4 py-2 text-sm",
  lg: "rounded-lg px-4 py-2.5 text-base",
  icon: "h-9 w-9 rounded-lg p-0",
};

export function Button({
  variant = "primary",
  size = "md",
  type = "button",
  className = "",
  children,
  ...props
}) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex cursor-pointer items-center justify-center gap-1.5 font-semibold transition disabled:cursor-not-allowed disabled:opacity-55",
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary,
        SIZE_CLASSES[size] || SIZE_CLASSES.md,
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}
