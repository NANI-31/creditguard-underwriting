import { BarChart3, Landmark, Menu, SlidersHorizontal, X } from "lucide-react";
import { useState } from "react";
import { WarmupBanner } from "@/components/common/WarmupBanner";
import { cn } from "@/lib/cn";

const NAV_ITEMS = [
  { id: "simulator", label: "Underwriting Simulator", icon: SlidersHorizontal },
  { id: "benchmarks", label: "CV & Holdout Benchmarks", icon: BarChart3 },
];

export function AppShell({ activeView, onSelectView, optimalTau, modelName, children }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleSelect = (viewId) => {
    onSelectView(viewId);
    setMobileMenuOpen(false);
  };

  const renderNavLinks = () => (
    <div className="space-y-6">
      <div>
        <p className="px-3 text-[11px] font-semibold uppercase tracking-widest text-slate-400">
          Workspace
        </p>
        <div className="mt-2 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = activeView === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelect(item.id)}
                className={cn(
                  "flex w-full cursor-pointer items-center gap-2.5 rounded-r-lg border-l-2 px-3 py-2 text-left text-sm font-medium transition",
                  isActive
                    ? "border-blue-400 bg-navy-light text-white"
                    : "border-transparent text-slate-300 hover:bg-navy-light/60 hover:text-white",
                )}
              >
                <Icon className="h-4 w-4 text-blue-400" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );

  const renderSidebarBody = () => (
    <>
      <div className="flex h-14 items-center gap-2.5 border-b border-white/10 px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-500 text-white shadow-sm">
          <Landmark className="h-4 w-4" />
        </div>
        <div>
          <span className="text-base font-bold tracking-tight text-white">CreditGuard</span>
          <p className="text-[11px] font-semibold uppercase tracking-widest text-blue-300">
            Risk Engine
          </p>
        </div>
      </div>

      <nav aria-label="Primary navigation" className="flex-1 overflow-y-auto px-3 py-5">
        {renderNavLinks()}
      </nav>

      <div className="border-t border-white/10 p-4 space-y-2.5">
        <div className="rounded-lg bg-navy-light/80 px-3 py-2.5">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Active Policy Cut-Off
          </p>
          <p className="mt-1 font-mono text-sm font-semibold text-white">
            tau* = {Number(optimalTau ?? 0.17).toFixed(2)}
          </p>
          <p className="mt-0.5 text-xs text-slate-300">+$1,200 TN / -$5,000 FN</p>
        </div>

        <div className="px-1">
          <p className="text-[11px] uppercase tracking-wide text-slate-400">Production Model</p>
          <p className="truncate text-sm font-semibold text-white">
            {modelName || "HistGradientBoosting"}
          </p>
        </div>
      </div>
    </>
  );

  return (
    <div className="h-screen overflow-hidden bg-canvas text-ink">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-60 flex-col bg-navy text-white lg:flex">
        {renderSidebarBody()}
      </aside>

      {mobileMenuOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            onClick={() => setMobileMenuOpen(false)}
            className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs"
          />
          <aside className="fixed inset-y-0 left-0 flex w-64 flex-col bg-navy text-white shadow-2xl">
            {renderSidebarBody()}
          </aside>
        </div>
      ) : null}

      <button
        type="button"
        aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
        onClick={() => setMobileMenuOpen((prev) => !prev)}
        className="fixed bottom-5 right-5 z-50 flex h-11 w-11 cursor-pointer items-center justify-center rounded-full bg-navy text-white shadow-lg transition hover:bg-navy-light lg:hidden"
      >
        {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
      </button>

      <div className="flex h-full flex-col overflow-hidden lg:pl-60">
        <WarmupBanner />

        <div className="custom-scrollbar stable-scrollbar flex-1 overflow-y-auto overflow-x-hidden">
          <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">{children}</main>
        </div>
      </div>
    </div>
  );
}
