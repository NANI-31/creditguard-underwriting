import { BarChart3, Layers } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";

export default function BenchmarkDashboard({ metricsSummary }) {
  const holdout = metricsSummary?.holdout_evaluation || {};
  const cvRows = [...(metricsSummary?.cv_benchmark || [])].sort(
    (a, b) => b.oof_profit_per_app_star - a.oof_profit_per_app_star,
  );
  const atStar = holdout.at_optimal_tau || {};
  const at050 = holdout.at_default_050 || {};
  const winnerName = metricsSummary?.winning_model?.name || "RandomForest";
  const maxProfit = Math.max(...cvRows.map((r) => r.oof_profit_per_app_star || 0), 1);

  return (
    <div className="space-y-6">
      <Card>
        <div className="mb-5 flex flex-wrap items-start justify-between gap-2 border-b border-stone-200/80 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-accent" />
              <CardTitle>Untouched 20% Holdout Evaluation</CardTitle>
            </div>
            <CardDescription>
              30,000 frozen holdout borrowers · Cost matrix: +₹12,000 TN yield vs -₹50,000 FN loss.
            </CardDescription>
          </div>
          <Badge variant="accent">Winner: {winnerName}</Badge>
        </div>

        {/* Holdout KPI Strip */}
        <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-stone-200/90 bg-canvas p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Accuracy @ tau* ({atStar.threshold?.toFixed(2) ?? "—"})
            </div>
            <div className="mt-1.5 font-mono text-2xl font-semibold tabular-nums text-ink">
              {atStar.accuracy ? `${(atStar.accuracy * 100).toFixed(2)}%` : "—"}
            </div>
            <div className="mt-1 text-xs text-ink-muted">
              vs {at050.accuracy ? `${(at050.accuracy * 100).toFixed(2)}%` : "—"} @ 0.50
            </div>
          </div>

          <div className="rounded-xl border border-stone-200/90 bg-canvas p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Recall @ tau* ({atStar.threshold?.toFixed(2) ?? "—"})
            </div>
            <div className="mt-1.5 font-mono text-2xl font-semibold tabular-nums text-accent-strong">
              {atStar.recall ? `${(atStar.recall * 100).toFixed(2)}%` : "—"}
            </div>
            <div className="mt-1 text-xs text-ink-muted">
              vs {at050.recall ? `${(at050.recall * 100).toFixed(2)}%` : "—"} @ 0.50
            </div>
          </div>

          <div className="rounded-xl border border-stone-200/90 bg-canvas p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              F1 Score @ tau* ({atStar.threshold?.toFixed(2) ?? "—"})
            </div>
            <div className="mt-1.5 font-mono text-2xl font-semibold tabular-nums text-ink">
              {atStar.f1 ? atStar.f1.toFixed(4) : "—"}
            </div>
            <div className="mt-1 text-xs text-ink-muted">
              vs {at050.f1 ? at050.f1.toFixed(4) : "—"} @ 0.50
            </div>
          </div>

          <div className="rounded-xl border border-emerald-700/20 bg-emerald-50/55 p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
              Profit Lift vs tau=0.50
            </div>
            <div className="mt-1.5 font-mono text-2xl font-semibold tabular-nums text-success">
              {holdout.profit_lift_vs_050_inr !== undefined
                ? `+₹${(holdout.profit_lift_vs_050_inr / 1e7).toFixed(2)} Cr`
                : "—"}
            </div>
            {atStar.profit_per_applicant !== undefined && at050.profit_per_applicant !== undefined ? (
              <div className="mt-1 font-mono text-xs tabular-nums text-ink-muted">
                ₹{atStar.profit_per_applicant.toLocaleString("en-IN")} vs ₹
                {at050.profit_per_applicant.toLocaleString("en-IN")} /app
              </div>
            ) : null}
          </div>
        </div>

        {/* Side-by-Side Policy Comparison Table */}
        <div className="mt-6 overflow-x-auto rounded-xl border border-stone-200/90">
          <table className="w-full border-collapse text-left text-sm">
            <thead className="bg-elevated/80">
              <tr className="border-b border-stone-200/90 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                <th className="px-4 py-3">Policy</th>
                <th className="px-3 py-3">Threshold</th>
                <th className="px-3 py-3">Accuracy</th>
                <th className="px-3 py-3">Precision</th>
                <th className="px-3 py-3">Recall</th>
                <th className="px-3 py-3">F1 Score</th>
                <th className="px-3 py-3">Approval Rate</th>
                <th className="px-4 py-3 text-right">Net Portfolio Profit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-200/70 bg-surface text-ink">
              <tr className="bg-teal-50/45 font-medium">
                <td className="px-4 py-3.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold">Cost-Optimal Policy (tau*)</span>
                    <Badge variant="success">Recommended</Badge>
                  </div>
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {atStar.threshold?.toFixed(2) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {atStar.accuracy?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {atStar.precision?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {atStar.recall?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono font-semibold tabular-nums text-accent-strong">
                  {atStar.f1?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {atStar.approval_rate ? `${(atStar.approval_rate * 100).toFixed(2)}%` : "—"}
                </td>
                <td className="px-4 py-3.5 text-right font-mono font-semibold tabular-nums text-success">
                  {atStar.net_profit !== undefined
                    ? `₹${atStar.net_profit.toLocaleString("en-IN")}`
                    : "—"}
                </td>
              </tr>
              <tr className="hover:bg-canvas/70">
                <td className="px-4 py-3.5 text-ink-muted">Naive Default Cut-Off (0.50)</td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {at050.threshold?.toFixed(2) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {at050.accuracy?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {at050.precision?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {at050.recall?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {at050.f1?.toFixed(4) ?? "—"}
                </td>
                <td className="px-3 py-3.5 font-mono tabular-nums">
                  {at050.approval_rate ? `${(at050.approval_rate * 100).toFixed(2)}%` : "—"}
                </td>
                <td className="px-4 py-3.5 text-right font-mono tabular-nums text-ink">
                  {at050.net_profit !== undefined
                    ? `₹${at050.net_profit.toLocaleString("en-IN")}`
                    : "—"}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </Card>

      {cvRows.length > 0 ? (
        <Card>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-stone-200/80 pb-4">
            <div>
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-accent" />
                <CardTitle>5-Fold Stratified CV Model Comparison</CardTitle>
              </div>
              <CardDescription>
                Ranked by out-of-fold Net Profit / Applicant across 120,000 training borrowers.
              </CardDescription>
            </div>
            <Badge variant="default">StratifiedKFold (k = 5)</Badge>
          </div>

          <div className="overflow-x-auto rounded-xl border border-stone-200/90">
            <table className="w-full border-collapse text-left text-sm">
              <thead className="bg-elevated/80">
                <tr className="border-b border-stone-200/90 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                  <th className="px-4 py-3">Model Family</th>
                  <th className="px-3 py-3">CV Accuracy (0.50)</th>
                  <th className="px-3 py-3">CV F1 (0.50)</th>
                  <th className="px-3 py-3">OOF tau*</th>
                  <th className="px-3 py-3">OOF F1 @ tau*</th>
                  <th className="px-3 py-3">OOF Recall @ tau*</th>
                  <th className="px-4 py-3 text-right">OOF Profit / App</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-200/70 bg-surface text-ink">
                {cvRows.map((row) => {
                  const isWinner = row.model === winnerName;
                  const barWidth = Math.min(
                    100,
                    Math.max(12, ((row.oof_profit_per_app_star || 0) / maxProfit) * 100),
                  );

                  return (
                    <tr
                      key={row.model}
                      className={isWinner ? "bg-teal-50/45" : "hover:bg-canvas/70"}
                    >
                      <td className="px-4 py-3.5">
                        <div className="flex items-center gap-2 font-semibold">
                          <span>{row.model}</span>
                          {isWinner ? <Badge variant="accent">Winner</Badge> : null}
                        </div>
                        <div className="mt-2 h-1.5 w-44 overflow-hidden rounded-full bg-elevated">
                          <div
                            className="h-full rounded-full bg-accent transition-all"
                            style={{ width: `${barWidth}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-3 py-3.5 font-mono tabular-nums">
                        {row.cv_accuracy.toFixed(4)}
                      </td>
                      <td className="px-3 py-3.5 font-mono tabular-nums">{row.cv_f1.toFixed(4)}</td>
                      <td className="px-3 py-3.5 font-mono tabular-nums">
                        {row.oof_tau_star.toFixed(2)}
                      </td>
                      <td className="px-3 py-3.5 font-mono font-semibold tabular-nums text-accent-strong">
                        {row.oof_f1_at_tau_star.toFixed(4)}
                      </td>
                      <td className="px-3 py-3.5 font-mono tabular-nums">
                        {row.oof_recall_at_tau_star.toFixed(4)}
                      </td>
                      <td className="px-4 py-3.5 text-right font-mono font-semibold tabular-nums text-success">
                        ₹{row.oof_profit_per_app_star.toLocaleString("en-IN")}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}
    </div>
  );
}
