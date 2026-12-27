import { Database, RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";
import { cn } from "@/lib/cn";

export default function AuditLogPanel({ auditData, loading, onRefresh }) {
  const logs = auditData?.logs || [];
  const connected = Boolean(auditData?.mysql_connected);
  const totalLogged = auditData?.total_logged ?? 0;

  return (
    <Card>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-accent" />
            <CardTitle>Private Credit Audit Ledger</CardTitle>
          </div>
          <CardDescription>
            Live scored borrower decisions persisted in TiDB Cloud MySQL ({totalLogged} total rows logged).
          </CardDescription>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant={connected ? "success" : "warning"}>
            {connected ? "TiDB MySQL Connected" : "MySQL Offline"}
          </Badge>
          <Button
            type="button"
            variant="secondary"
            size="xs"
            disabled={loading}
            onClick={onRefresh}
            className="px-3 py-1.5"
          >
            <RefreshCw className={cn("h-3.5 w-3.5", loading && "animate-spin")} />
            <span>Refresh</span>
          </Button>
        </div>
      </div>

      {logs.length === 0 ? (
        <div className="rounded-xl border border-dashed border-stone-300 bg-canvas px-4 py-7 text-center text-sm text-ink-muted">
          {connected
            ? "No underwriting applications logged yet. Click 'Log Decision to MySQL' above to persist a scored loan."
            : "Connect FastAPI with TIDB_* credentials to view persisted underwriting audit records."}
        </div>
      ) : (
        <div className="custom-scrollbar max-h-96 overflow-auto rounded-xl border border-stone-200/90">
          <table className="w-full border-collapse text-left text-xs sm:text-sm">
            <thead className="sticky top-0 z-10 bg-elevated/95 backdrop-blur-xs">
              <tr className="border-b border-stone-200/90 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                <th className="px-3.5 py-2.5">ID</th>
                <th className="px-3 py-2.5">Age</th>
                <th className="px-3 py-2.5">Util</th>
                <th className="px-3 py-2.5">DTI</th>
                <th className="px-3 py-2.5">PD %</th>
                <th className="px-3 py-2.5">Cut-off</th>
                <th className="px-3 py-2.5">Decision</th>
                <th className="px-3 py-2.5">Risk Tier</th>
                <th className="px-3.5 py-2.5 text-right">Expected EV</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-200/70 bg-surface">
              {logs.map((row) => {
                const isApprove = row.decision === "APPROVE";
                const ev = Number(row.expected_profit_inr || 0);
                return (
                  <tr key={row.id} className="transition hover:bg-canvas/80">
                    <td className="px-3.5 py-2.5 font-mono tabular-nums text-ink-muted">
                      #{row.id}
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums">{row.age}</td>
                    <td className="px-3 py-2.5 font-mono tabular-nums">
                      {(Number(row.revolving_utilization) * 100).toFixed(0)}%
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums">
                      {Number(row.debt_ratio).toFixed(2)}
                    </td>
                    <td className="px-3 py-2.5 font-mono font-semibold tabular-nums text-ink">
                      {(Number(row.default_probability) * 100).toFixed(2)}%
                    </td>
                    <td className="px-3 py-2.5 font-mono tabular-nums text-ink-muted">
                      {Number(row.threshold_used).toFixed(2)}
                    </td>
                    <td className="px-3 py-2.5">
                      <Badge variant={isApprove ? "success" : "danger"}>{row.decision}</Badge>
                    </td>
                    <td className="px-3 py-2.5 text-xs font-semibold tracking-wide text-ink">
                      {row.risk_tier}
                    </td>
                    <td
                      className={cn(
                        "px-3.5 py-2.5 text-right font-mono font-semibold tabular-nums",
                        ev >= 0 ? "text-success" : "text-danger",
                      )}
                    >
                      {ev >= 0 ? "+₹" : "-₹"}
                      {Math.abs(ev).toLocaleString("en-IN", { maximumFractionDigits: 0 })}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
