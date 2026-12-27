import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";
import { cn } from "@/lib/cn";

const PRESET_META = {
  prime_low_risk: {
    icon: ShieldCheck,
    badgeVariant: "success",
    tierLabel: "Prime",
    iconColor: "text-success",
    topStrip: "border-t-emerald-600",
    activeRing: "border-emerald-700/40 bg-emerald-50/40 ring-1 ring-emerald-700/20",
  },
  borderline_high_dti: {
    icon: AlertTriangle,
    badgeVariant: "warning",
    tierLabel: "Borderline",
    iconColor: "text-warning",
    topStrip: "border-t-amber-600",
    activeRing: "border-amber-700/40 bg-amber-50/40 ring-1 ring-amber-700/20",
  },
  severe_delinquency: {
    icon: ShieldAlert,
    badgeVariant: "danger",
    tierLabel: "High Risk",
    iconColor: "text-danger",
    topStrip: "border-t-rose-600",
    activeRing: "border-rose-700/40 bg-rose-50/40 ring-1 ring-rose-700/20",
  },
};

export default function PresetSelector({ presets, activePresetId, onSelectPreset }) {
  return (
    <Card>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <CardTitle>Borrower Profile Presets</CardTitle>
          <CardDescription>
            Select a canonical underwriting archetype to inspect live default probability and expected value.
          </CardDescription>
        </div>
        <Badge variant="accent">3 Archetypes</Badge>
      </div>

      <div className="grid grid-cols-1 gap-3.5 md:grid-cols-3">
        {presets.map((preset) => {
          const meta = PRESET_META[preset.id] || PRESET_META.prime_low_risk;
          const Icon = meta.icon;
          const isActive = activePresetId === preset.id;
          const app = preset.application || {};
          const income = Number(app.monthly_income ?? 0).toLocaleString("en-IN");
          const dti = Number(app.debt_ratio ?? 0).toFixed(2);
          const util = `${Math.round(Number(app.revolving_utilization ?? 0) * 100)}%`;

          return (
            <button
              key={preset.id}
              type="button"
              onClick={() => onSelectPreset(preset)}
              className={cn(
                "group flex cursor-pointer flex-col justify-between rounded-xl border border-stone-200/90 border-t-3 p-4 text-left transition",
                meta.topStrip,
                isActive
                  ? meta.activeRing
                  : "bg-canvas/65 hover:border-stone-300 hover:bg-surface hover:shadow-xs",
              )}
            >
              <div>
                <div className="mb-2 flex w-full items-center justify-between gap-2">
                  <div className="flex items-center gap-2 font-semibold text-ink">
                    <Icon className={cn("h-4 w-4 shrink-0", meta.iconColor)} />
                    <span className="text-sm">{preset.label}</span>
                  </div>
                  <Badge variant={meta.badgeVariant}>{meta.tierLabel}</Badge>
                </div>
                <p className="text-xs leading-relaxed text-ink-muted">{preset.description}</p>
              </div>

              <div className="mt-3.5 flex flex-wrap items-center gap-1.5 border-t border-stone-200/80 pt-3">
                <span className="rounded-md border border-stone-200/80 bg-surface px-2 py-0.5 font-mono text-[11px] font-medium tabular-nums text-ink">
                  Income ₹{income}
                </span>
                <span className="rounded-md border border-stone-200/80 bg-surface px-2 py-0.5 font-mono text-[11px] font-medium tabular-nums text-ink">
                  DTI {dti}
                </span>
                <span className="rounded-md border border-stone-200/80 bg-surface px-2 py-0.5 font-mono text-[11px] font-medium tabular-nums text-ink">
                  Util {util}
                </span>
              </div>
            </button>
          );
        })}
      </div>
    </Card>
  );
}
