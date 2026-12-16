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
  },
  borderline_high_dti: {
    icon: AlertTriangle,
    badgeVariant: "warning",
    tierLabel: "Borderline",
    iconColor: "text-warning",
  },
  severe_delinquency: {
    icon: ShieldAlert,
    badgeVariant: "danger",
    tierLabel: "High Risk",
    iconColor: "text-danger",
  },
};

export default function PresetSelector({ presets, activePresetId, onSelectPreset }) {
  return (
    <Card>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <CardTitle>One-Click Borrower Presets</CardTitle>
          <CardDescription>Load canonical underwriting archetypes to inspect real-time PD and EV.</CardDescription>
        </div>
        <Badge variant="accent">3 Archetypes</Badge>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {presets.map((preset) => {
          const meta = PRESET_META[preset.id] || PRESET_META.prime_low_risk;
          const Icon = meta.icon;
          const isActive = activePresetId === preset.id;

          return (
            <button
              key={preset.id}
              type="button"
              onClick={() => onSelectPreset(preset)}
              className={cn(
                "flex cursor-pointer flex-col items-start rounded-xl border p-4 text-left transition",
                isActive
                  ? "border-accent bg-blue-50/50 ring-1 ring-accent"
                  : "border-slate-200 bg-canvas/60 hover:border-blue-300 hover:bg-surface",
              )}
            >
              <div className="mb-2 flex w-full items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-semibold text-ink">
                  <Icon className={cn("h-4 w-4 shrink-0", meta.iconColor)} />
                  <span className="text-sm">{preset.label}</span>
                </div>
                <Badge variant={meta.badgeVariant}>{meta.tierLabel}</Badge>
              </div>
              <p className="text-xs leading-relaxed text-ink-muted">{preset.description}</p>
            </button>
          );
        })}
      </div>
    </Card>
  );
}
