import { CheckCircle2, Database, FileText, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";
import { cn } from "@/lib/cn";

const TIER_VARIANTS = {
  PRIME: "success",
  STANDARD: "accent",
  SUBPRIME: "warning",
  HIGH_RISK: "danger",
};

export default function DecisionSummary({
  result,
  loading,
  savingAudit,
  onPersistDecision,
}) {
  if (!result) {
    return (
      <Card className="flex h-full min-h-80 items-center justify-center text-sm text-ink-muted">
        Loading credit policy evaluation...
      </Card>
    );
  }

  const isApprove = result.decision === "APPROVE";
  const pdPctValue = Math.min(100, Math.max(0, result.default_probability * 100));
  const tauPctValue = Math.min(100, Math.max(0, result.threshold_used * 100));
  const pdPct = pdPctValue.toFixed(2);
  const tauPct = tauPctValue.toFixed(0);

  return (
    <Card className="flex h-full flex-col justify-between">
      <div>
        {/* Ticket Header */}
        <div className="mb-5 flex flex-wrap items-start justify-between gap-2 border-b border-stone-200/80 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-accent" />
              <CardTitle>Credit Policy Ticket</CardTitle>
            </div>
            <CardDescription>
              Real-time calibrated default probability and asymmetric expected-value ledger.
            </CardDescription>
          </div>
          <Badge variant={TIER_VARIANTS[result.risk_tier] || "accent"}>{result.risk_tier}</Badge>
        </div>

        {/* Editorial Verdict Banner */}
        <div
          className={cn(
            "mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border p-5",
            isApprove
              ? "border-emerald-700/20 bg-emerald-50/60"
              : "border-rose-700/20 bg-rose-50/60",
          )}
        >
          <div className="flex items-center gap-3.5">
            <div
              className={cn(
                "flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border bg-surface shadow-2xs",
                isApprove ? "border-emerald-700/20 text-success" : "border-rose-700/20 text-danger",
              )}
            >
              {isApprove ? (
                <CheckCircle2 className="h-6 w-6" />
              ) : (
                <XCircle className="h-6 w-6" />
              )}
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-widest text-ink-muted">
                Credit Policy Verdict {loading ? "· Recalculating" : ""}
              </div>
              <div
                className={cn(
                  "font-serif text-4xl leading-none tracking-tight",
                  isApprove ? "text-success" : "text-danger",
                )}
              >
                {result.decision}
              </div>
            </div>
          </div>

          <div className="text-right">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Default Probability (PD)
            </div>
            <div className="mt-0.5 font-mono text-3xl font-semibold tabular-nums text-ink">
              {pdPct}%
            </div>
            <div className="font-mono text-xs tabular-nums text-ink-muted">
              Policy cut-off tau = {tauPct}%
            </div>
          </div>
        </div>

        {/* Visual Segmented PD vs Cut-off Gauge */}
        <div className="mb-6 rounded-xl border border-stone-200/90 bg-canvas/70 p-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-ink-muted">
            <span className="font-mono tabular-nums">0% Safe</span>
            <span className="font-mono font-semibold tabular-nums text-ink">
              Cut-off Needle ({tauPct}%)
            </span>
            <span className="font-mono tabular-nums">100% Risk</span>
          </div>

          <div className="relative py-1.5">
            {/* Segmented Risk Zones */}
            <div className="relative flex h-3.5 w-full overflow-hidden rounded-full border border-stone-200/90 bg-elevated">
              <div
                className="h-full bg-emerald-600/25 transition-all duration-300"
                style={{ width: `${tauPctValue}%` }}
              />
              <div
                className="h-full bg-rose-600/20 transition-all duration-300"
                style={{ width: `${100 - tauPctValue}%` }}
              />

              {/* Active PD Fill Bar */}
              <div
                className={cn(
                  "absolute inset-y-0 left-0 rounded-l-full transition-all duration-300",
                  isApprove ? "bg-success" : "bg-danger",
                )}
                style={{ width: `${pdPctValue}%` }}
              />
            </div>

            {/* Sharp Dark Needle Marker at tau */}
            <div
              className="pointer-events-none absolute top-0 bottom-0 -translate-x-1/2"
              style={{ left: `${tauPctValue}%` }}
              aria-hidden="true"
            >
              <div className="mx-auto h-full w-0.5 bg-navy shadow-[0_0_0_1px_rgba(255,255,255,0.8)]" />
              <div className="mx-auto -mt-0.5 h-1.5 w-1.5 rotate-45 bg-navy" />
            </div>
          </div>

          <div className="mt-2 flex items-center justify-between text-[11px] text-ink-muted">
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2 w-2 rounded-full bg-success" />
              Approve Zone (&lt; {tauPct}%)
            </span>
            <span className="font-mono font-medium tabular-nums text-ink">
              Observed PD: {pdPct}%
            </span>
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2 w-2 rounded-full bg-danger" />
              Decline Zone (≥ {tauPct}%)
            </span>
          </div>
        </div>

        {/* 3 Financial Ledger Tiles */}
        <div className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-stone-200/90 bg-canvas p-3.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Expected Yield
            </div>
            <div className="mt-1.5 font-mono text-lg font-semibold tabular-nums text-success">
              +₹{result.expected_yield_inr.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
            </div>
          </div>
          <div className="rounded-xl border border-stone-200/90 bg-canvas p-3.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Expected Loss
            </div>
            <div className="mt-1.5 font-mono text-lg font-semibold tabular-nums text-danger">
              -₹{result.expected_loss_inr.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
            </div>
          </div>
          <div className="rounded-xl border border-stone-200/90 bg-elevated/60 p-3.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Net Expected EV
            </div>
            <div
              className={cn(
                "mt-1.5 font-mono text-lg font-semibold tabular-nums",
                result.expected_profit_inr >= 0 ? "text-accent-strong" : "text-danger",
              )}
            >
              {result.expected_profit_inr >= 0 ? "+₹" : "-₹"}
              {Math.abs(result.expected_profit_inr).toLocaleString("en-IN", {
                maximumFractionDigits: 0,
              })}
            </div>
          </div>
        </div>

        {/* Structured Key Risk Drivers */}
        <div>
          <h3 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-ink-muted">
            Key Risk Drivers
          </h3>
          <ul className="space-y-2 text-sm text-ink">
            {result.key_risk_drivers.map((driver, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2.5 rounded-xl border border-stone-200/90 bg-canvas/75 px-3.5 py-2.5"
              >
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />
                <span>{driver}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Footer Status & Persistence */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-stone-200/90 pt-4 text-xs text-ink-muted">
        <div className="flex flex-wrap items-center gap-2">
          <span>
            Engine: <span className="font-semibold text-ink">{result.model_name}</span>
          </span>
          <Badge variant={result.source === "api" ? "success" : "warning"}>
            {result.source === "api" ? "FastAPI Live" : "Offline Fallback"}
          </Badge>
          {result.persisted_to_db ? (
            <Badge variant="accent">Saved to MySQL #{result.audit_log_id}</Badge>
          ) : null}
        </div>

        {onPersistDecision ? (
          <Button
            type="button"
            variant="primary"
            size="xs"
            disabled={loading || savingAudit || result.source !== "api"}
            onClick={onPersistDecision}
            className="px-3 py-1.5"
          >
            <Database className="h-3.5 w-3.5" />
            <span>{savingAudit ? "Saving..." : "Log Decision to MySQL"}</span>
          </Button>
        ) : null}
      </div>
    </Card>
  );
}
