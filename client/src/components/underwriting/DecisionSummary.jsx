import { Activity, CheckCircle2, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";
import { cn } from "@/lib/cn";

const TIER_VARIANTS = {
  PRIME: "success",
  STANDARD: "accent",
  SUBPRIME: "warning",
  HIGH_RISK: "danger",
};

export default function DecisionSummary({ result, loading }) {
  if (!result) {
    return (
      <Card className="flex h-full items-center justify-center text-sm text-ink-muted">
        Loading underwriting decision...
      </Card>
    );
  }

  const isApprove = result.decision === "APPROVE";
  const pdPct = (result.default_probability * 100).toFixed(2);
  const tauPct = (result.threshold_used * 100).toFixed(0);

  return (
    <Card className="flex flex-col justify-between">
      <div>
        <div className="mb-5 flex flex-wrap items-start justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-accent" />
              <CardTitle>Real-Time Underwriting Decision</CardTitle>
            </div>
            <CardDescription>Calibrated expected-loss evaluation for current profile.</CardDescription>
          </div>
          <Badge variant={TIER_VARIANTS[result.risk_tier] || "accent"}>{result.risk_tier}</Badge>
        </div>

        <div
          className={cn(
            "mb-5 flex flex-wrap items-center justify-between gap-4 rounded-xl border p-4",
            isApprove
              ? "border-emerald-200 bg-emerald-50/70"
              : "border-rose-200 bg-rose-50/70",
          )}
        >
          <div className="flex items-center gap-3">
            {isApprove ? (
              <CheckCircle2 className="h-9 w-9 shrink-0 text-success" />
            ) : (
              <XCircle className="h-9 w-9 shrink-0 text-danger" />
            )}
            <div>
              <div className="text-xs font-medium uppercase tracking-wider text-ink-muted">
                Credit Policy Decision {loading ? "(updating...)" : ""}
              </div>
              <div
                className={cn(
                  "text-2xl font-bold tracking-tight",
                  isApprove ? "text-success" : "text-danger",
                )}
              >
                {result.decision}
              </div>
            </div>
          </div>

          <div className="text-right">
            <div className="text-xs font-medium text-ink-muted">Default Probability (PD)</div>
            <div className="font-mono text-2xl font-bold text-ink">{pdPct}%</div>
            <div className="text-xs text-ink-muted">Cut-off tau: {tauPct}%</div>
          </div>
        </div>

        <div className="mb-5">
          <div className="mb-1.5 flex justify-between text-xs text-ink-muted">
            <span>0% PD</span>
            <span>Cut-off ({tauPct}%)</span>
            <span>100% PD</span>
          </div>
          <div className="relative h-3 w-full overflow-hidden rounded-full bg-slate-200">
            <div
              className={cn(
                "h-full transition-all duration-300",
                isApprove ? "bg-success" : "bg-danger",
              )}
              style={{ width: `${Math.min(100, result.default_probability * 100)}%` }}
            />
            <div
              className="absolute top-0 h-full w-0.5 bg-navy"
              style={{ left: `${result.threshold_used * 100}%` }}
            />
          </div>
        </div>

        <div className="mb-5 grid grid-cols-3 gap-3">
          <div className="rounded-lg border border-slate-200 bg-canvas p-3">
            <div className="text-xs font-medium text-ink-muted">Expected Yield</div>
            <div className="mt-1 font-mono text-base font-semibold text-success">
              +${result.expected_yield_usd.toFixed(0)}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-canvas p-3">
            <div className="text-xs font-medium text-ink-muted">Expected Loss</div>
            <div className="mt-1 font-mono text-base font-semibold text-danger">
              -${result.expected_loss_usd.toFixed(0)}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-canvas p-3">
            <div className="text-xs font-medium text-ink-muted">Expected Net EV</div>
            <div
              className={cn(
                "mt-1 font-mono text-base font-semibold",
                result.expected_profit_usd >= 0 ? "text-accent" : "text-danger",
              )}
            >
              {result.expected_profit_usd >= 0 ? "+" : "-"}$
              {Math.abs(result.expected_profit_usd).toFixed(0)}
            </div>
          </div>
        </div>

        <div>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">
            Key Risk Drivers
          </h3>
          <ul className="space-y-1.5 text-sm text-ink">
            {result.key_risk_drivers.map((driver, idx) => (
              <li
                key={idx}
                className="rounded-lg border border-slate-200 bg-canvas px-3 py-2"
              >
                {driver}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-3 text-xs text-ink-muted">
        <span>
          Engine: <span className="font-medium text-ink">{result.model_name}</span>
        </span>
        <Badge variant={result.source === "api" ? "success" : "warning"}>
          {result.source === "api" ? "FastAPI Live" : "Offline Fallback"}
        </Badge>
      </div>
    </Card>
  );
}
