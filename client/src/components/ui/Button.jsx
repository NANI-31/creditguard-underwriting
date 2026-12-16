import { cn } from "@/lib/cn";

const VARIANT_CLASSES = {
  primary: "bg-accent text-white shadow-xs hover:bg-accent-strong",
  secondary:
    "border border-slate-200 bg-surface text-ink shadow-2xs hover:border-blue-300 hover:bg-blue-50/50 hover:text-accent",
  subtle: "border border-slate-200 bg-canvas text-ink-muted hover:border-slate-300 hover:text-ink",
  danger: "border border-rose-200 bg-rose-50 text-danger hover:bg-rose-100",
  ghost: "text-ink-muted hover:bg-elevated hover:text-ink",
};

const SIZE_CLASSES = {
  xs: "rounded-md px-2.5 py-1 text-xs",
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
