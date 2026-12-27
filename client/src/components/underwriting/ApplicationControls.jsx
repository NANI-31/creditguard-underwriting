import { RotateCcw, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";

function SliderField({ label, value, min, max, step, displayValue, onChange }) {
  const pct = max > min ? Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100)) : 0;

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-medium text-ink">{label}</span>
        <span className="rounded-md border border-stone-200/90 bg-canvas px-2 py-0.5 font-mono text-xs font-semibold tabular-nums text-accent-strong">
          {displayValue}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        style={{
          background: `linear-gradient(to right, #0f766e 0%, #0f766e ${pct}%, #e5dfd3 ${pct}%, #e5dfd3 100%)`,
        }}
        className="ledger-slider"
      />
    </div>
  );
}

export default function ApplicationControls({
  application,
  thresholdTau,
  optimalTau,
  onChangeField,
  onChangeThreshold,
}) {
  return (
    <Card className="flex h-full flex-col justify-between">
      <div>
        <div className="mb-5 flex flex-wrap items-start justify-between gap-3 border-b border-stone-200/80 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-4 w-4 text-accent" />
              <CardTitle>Credit Bureau Inputs</CardTitle>
            </div>
            <CardDescription>
              Adjust applicant bureau attributes and test sensitivity around the policy cut-off.
            </CardDescription>
          </div>
        </div>

        <div className="space-y-4">
          <SliderField
            label="Monthly Income (₹)"
            value={application.monthly_income ?? 0}
            min={0}
            max={25000}
            step={250}
            displayValue={`₹${(application.monthly_income ?? 0).toLocaleString("en-IN")}`}
            onChange={(v) => onChangeField("monthly_income", v)}
          />

          <SliderField
            label="Debt-to-Income Ratio (DebtRatio)"
            value={application.debt_ratio}
            min={0}
            max={2.0}
            step={0.02}
            displayValue={application.debt_ratio.toFixed(2)}
            onChange={(v) => onChangeField("debt_ratio", v)}
          />

          <SliderField
            label="Revolving Credit Utilization"
            value={application.revolving_utilization}
            min={0}
            max={1.5}
            step={0.02}
            displayValue={`${(application.revolving_utilization * 100).toFixed(0)}%`}
            onChange={(v) => onChangeField("revolving_utilization", v)}
          />

          <SliderField
            label="Borrower Age (Years)"
            value={application.age}
            min={18}
            max={85}
            step={1}
            displayValue={`${application.age} yrs`}
            onChange={(v) => onChangeField("age", v)}
          />

          <div className="pt-1">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">
              Delinquency History (Past-Due Incidents)
            </p>
            <div className="grid grid-cols-3 gap-2.5">
              <label className="block rounded-xl border border-stone-200/90 bg-canvas/70 p-2.5 transition focus-within:border-accent focus-within:bg-surface">
                <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                  30-59d
                </span>
                <input
                  type="number"
                  min={0}
                  max={20}
                  value={application.past_due_30_59}
                  onChange={(e) =>
                    onChangeField("past_due_30_59", Math.max(0, Number(e.target.value)))
                  }
                  className="w-full bg-transparent font-mono text-sm font-semibold tabular-nums text-ink focus:outline-none"
                />
              </label>
              <label className="block rounded-xl border border-stone-200/90 bg-canvas/70 p-2.5 transition focus-within:border-accent focus-within:bg-surface">
                <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                  60-89d
                </span>
                <input
                  type="number"
                  min={0}
                  max={20}
                  value={application.past_due_60_89}
                  onChange={(e) =>
                    onChangeField("past_due_60_89", Math.max(0, Number(e.target.value)))
                  }
                  className="w-full bg-transparent font-mono text-sm font-semibold tabular-nums text-ink focus:outline-none"
                />
              </label>
              <label className="block rounded-xl border border-stone-200/90 bg-canvas/70 p-2.5 transition focus-within:border-accent focus-within:bg-surface">
                <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                  90+d
                </span>
                <input
                  type="number"
                  min={0}
                  max={20}
                  value={application.past_due_90_plus}
                  onChange={(e) =>
                    onChangeField("past_due_90_plus", Math.max(0, Number(e.target.value)))
                  }
                  className="w-full bg-transparent font-mono text-sm font-semibold tabular-nums text-ink focus:outline-none"
                />
              </label>
            </div>
          </div>
        </div>
      </div>

      {/* Tinted Policy Threshold Zone */}
      <div className="mt-6 rounded-xl border border-stone-200/90 bg-elevated/65 p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="h-4 w-4 text-accent" />
            <span className="text-xs font-semibold uppercase tracking-wider text-ink">
              Policy Threshold Zone
            </span>
          </div>
          <Button variant="secondary" size="xs" onClick={() => onChangeThreshold(optimalTau)}>
            <RotateCcw className="h-3 w-3" />
            <span>Reset tau* ({optimalTau.toFixed(2)})</span>
          </Button>
        </div>

        <SliderField
          label="Underwriting Cut-Off (tau)"
          value={thresholdTau}
          min={0.05}
          max={0.95}
          step={0.01}
          displayValue={`${(thresholdTau * 100).toFixed(0)}% PD`}
          onChange={onChangeThreshold}
        />

        <p className="mt-2.5 text-xs leading-relaxed text-ink-muted">
          Decision rule:{" "}
          <span className="font-mono font-semibold text-ink">PD ≥ tau ⇒ DECLINE</span>. Profit-optimal{" "}
          <span className="font-mono font-semibold text-accent-strong">
            tau* = {optimalTau.toFixed(2)}
          </span>{" "}
          balances +₹12,000 yield against -₹50,000 default loss.
        </p>
      </div>
    </Card>
  );
}
