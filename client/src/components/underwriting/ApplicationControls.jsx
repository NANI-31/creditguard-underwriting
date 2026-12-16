import { RotateCcw, SlidersHorizontal } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";

function SliderField({ label, value, min, max, step, displayValue, onChange }) {
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-medium text-ink">{label}</span>
        <span className="font-mono text-sm font-semibold text-accent">{displayValue}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="h-2 w-full cursor-pointer appearance-none rounded-lg bg-slate-200"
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
    <Card>
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-4 w-4 text-accent" />
            <CardTitle>Borrower &amp; Policy Controls</CardTitle>
          </div>
          <CardDescription>Adjust credit bureau attributes and decision threshold.</CardDescription>
        </div>
        <Button variant="secondary" size="xs" onClick={() => onChangeThreshold(optimalTau)}>
          <RotateCcw className="h-3 w-3" />
          <span>Reset tau* ({optimalTau.toFixed(2)})</span>
        </Button>
      </div>

      <div className="space-y-4">
        <SliderField
          label="Monthly Income ($)"
          value={application.monthly_income ?? 0}
          min={0}
          max={25000}
          step={250}
          displayValue={`$${(application.monthly_income ?? 0).toLocaleString()}`}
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

        <div className="grid grid-cols-3 gap-3 pt-1">
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-ink-muted">30-59d Late</span>
            <input
              type="number"
              min={0}
              max={20}
              value={application.past_due_30_59}
              onChange={(e) => onChangeField("past_due_30_59", Math.max(0, Number(e.target.value)))}
              className="w-full rounded-lg border border-slate-200 bg-surface px-3 py-2 font-mono text-sm text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-blue-500/15"
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-ink-muted">60-89d Late</span>
            <input
              type="number"
              min={0}
              max={20}
              value={application.past_due_60_89}
              onChange={(e) => onChangeField("past_due_60_89", Math.max(0, Number(e.target.value)))}
              className="w-full rounded-lg border border-slate-200 bg-surface px-3 py-2 font-mono text-sm text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-blue-500/15"
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-xs font-medium text-ink-muted">90+d Late</span>
            <input
              type="number"
              min={0}
              max={20}
              value={application.past_due_90_plus}
              onChange={(e) => onChangeField("past_due_90_plus", Math.max(0, Number(e.target.value)))}
              className="w-full rounded-lg border border-slate-200 bg-surface px-3 py-2 font-mono text-sm text-ink focus:border-accent focus:outline-none focus:ring-2 focus:ring-blue-500/15"
            />
          </label>
        </div>

        <div className="border-t border-slate-200 pt-4">
          <SliderField
            label="Underwriting Cut-Off Threshold (tau)"
            value={thresholdTau}
            min={0.05}
            max={0.95}
            step={0.01}
            displayValue={`${(thresholdTau * 100).toFixed(0)}% PD`}
            onChange={onChangeThreshold}
          />
          <p className="mt-1.5 text-xs text-ink-muted">
            Loans with predicted Default Probability ≥ tau are declined. Profit-optimal tau* ={" "}
            <span className="font-mono font-semibold text-ink">{optimalTau.toFixed(2)}</span>.
          </p>
        </div>
      </div>
    </Card>
  );
}
