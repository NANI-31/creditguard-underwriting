import { BarChart3, Landmark, Menu, SlidersHorizontal, X } from "lucide-react";
import { useState } from "react";
import { WarmupBanner } from "@/components/common/WarmupBanner";
import { cn } from "@/lib/cn";

const NAV_ITEMS = [
  { id: "simulator", label: "Underwriting Desk", icon: SlidersHorizontal },
  { id: "benchmarks", label: "Model Benchmarks", icon: BarChart3 },
];

export function AppShell({ activeView, onSelectView, optimalTau, modelName, children }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleSelect = (viewId) => {
    onSelectView(viewId);
    setMobileMenuOpen(false);
  };

  const formattedTau = Number(optimalTau ?? 0.2).toFixed(2);
  const activeModel = modelName || "RandomForest";

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="sticky top-0 z-40 border-b border-stone-200/90 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          {/* Left: Brand Emblem */}
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-navy text-white shadow-xs ring-1 ring-navy/10">
              <Landmark className="h-4.5 w-4.5 text-emerald-300" />
            </div>
            <div className="leading-tight">
              <div className="flex items-center gap-2">
                <span className="text-base font-bold tracking-tight text-ink">CreditGuard</span>
                <span className="hidden rounded-full border border-teal-700/20 bg-teal-50/90 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-widest text-accent-strong sm:inline-flex">
                  Desk
                </span>
              </div>
              <p className="text-[11px] font-medium tracking-wide text-ink-muted">
                Underwriting &amp; Risk Desk
              </p>
            </div>
          </div>

          {/* Center: Segmented Tab Switcher */}
          <nav
            aria-label="Primary navigation"
            className="hidden items-center rounded-xl border border-stone-200/90 bg-elevated/70 p-1 md:flex"
          >
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeView === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleSelect(item.id)}
                  className={cn(
                    "inline-flex cursor-pointer items-center gap-2 rounded-lg px-3.5 py-1.5 text-sm font-semibold transition",
                    isActive
                      ? "bg-surface text-ink shadow-xs ring-1 ring-stone-200/80"
                      : "text-ink-muted hover:text-ink",
                  )}
                >
                  <Icon className={cn("h-3.5 w-3.5", isActive ? "text-accent" : "text-ink-muted")} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Right: Live Policy Chip + Mobile Menu Trigger */}
          <div className="flex items-center gap-2.5">
            <div className="hidden items-center gap-3 rounded-xl border border-stone-200/90 bg-canvas px-3 py-1.5 text-xs lg:flex">
              <div className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-success" />
                <span className="font-mono font-semibold tabular-nums text-ink">
                  tau* = {formattedTau}
                </span>
              </div>
              <span className="h-3.5 w-px bg-stone-200" aria-hidden="true" />
              <span className="font-mono tabular-nums text-ink-muted">+₹12k / -₹50k</span>
              <span className="h-3.5 w-px bg-stone-200" aria-hidden="true" />
              <span className="max-w-28 truncate font-semibold text-accent-strong" title={activeModel}>
                {activeModel}
              </span>
            </div>

            <button
              type="button"
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={mobileMenuOpen}
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-lg border border-stone-200/90 bg-surface text-ink transition hover:bg-elevated md:hidden"
            >
              {mobileMenuOpen ? <X className="h-4.5 w-4.5" /> : <Menu className="h-4.5 w-4.5" />}
            </button>
          </div>
        </div>

        {/* Mobile Drawer / Tabs */}
        {mobileMenuOpen ? (
          <div className="border-t border-stone-200/90 bg-surface px-4 py-3 shadow-sm md:hidden">
            <div className="flex flex-col gap-1.5">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const isActive = activeView === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleSelect(item.id)}
                    className={cn(
                      "flex w-full cursor-pointer items-center justify-between rounded-lg px-3 py-2 text-sm font-semibold transition",
                      isActive
                        ? "bg-elevated text-ink ring-1 ring-stone-200/90"
                        : "text-ink-muted hover:bg-canvas hover:text-ink",
                    )}
                  >
                    <span className="flex items-center gap-2">
                      <Icon className={cn("h-4 w-4", isActive ? "text-accent" : "text-ink-muted")} />
                      <span>{item.label}</span>
                    </span>
                    {isActive ? (
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-accent">
                        Active
                      </span>
                    ) : null}
                  </button>
                );
              })}
            </div>
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-stone-200/90 bg-canvas px-3 py-2 text-xs">
              <span className="font-mono font-semibold tabular-nums text-ink">
                tau* = {formattedTau} · +₹12k / -₹50k
              </span>
              <span className="font-semibold text-accent-strong">{activeModel}</span>
            </div>
          </div>
        ) : null}
      </header>

      <WarmupBanner />

      <main className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">{children}</main>
    </div>
  );
}
