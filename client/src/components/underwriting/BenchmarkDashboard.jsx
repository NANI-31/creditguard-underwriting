import { BarChart3 } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Card, CardDescription, CardTitle } from "@/components/ui/Card";

export default function BenchmarkDashboard({ metricsSummary }) {
  const holdout = metricsSummary?.holdout_evaluation || {};
  const cvRows = [...(metricsSummary?.cv_benchmark || [])].sort(
    (a, b) => b.cv_pr_auc - a.cv_pr_auc,
  );
  const atStar = holdout.at_optimal_tau || {};
  const at050 = holdout.at_default_050 || {};
  const winnerName = metricsSummary?.winning_model?.name || "HistGradientBoosting";

  return (
    <div className="space-y-6">
      <Card>
        <div className="mb-5 flex flex-wrap items-start justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-accent" />
              <CardTitle>Untouched 20% Holdout Evaluation</CardTitle>
            </div>
            <CardDescription>
              30,000 frozen holdout borrowers · Cost matrix: +$1,200 TN yield vs -$5,000 FN loss.
            </CardDescription>
          </div>
          <Badge variant="accent">Winner: {winnerName}</Badge>
        </div>

        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <div className="rounded-lg border border-slate-200 bg-canvas p-4">
            <div className="text-xs font-medium text-ink-muted">Holdout PR-AUC</div>
            <div className="mt-1 font-mono text-xl font-bold text-accent">
              {holdout.pr_auc ? holdout.pr_auc.toFixed(4) : "—"}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-canvas p-4">
            <div className="text-xs font-medium text-ink-muted">Holdout ROC-AUC</div>
            <div className="mt-1 font-mono text-xl font-bold text-ink">
              {holdout.roc_auc ? holdout.roc_auc.toFixed(4) : "—"}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-canvas p-4">
            <div className="text-xs font-medium text-ink-muted">
              F2 @ tau* ({atStar.threshold ?? "—"})
            </div>
            <div className="mt-1 font-mono text-xl font-bold text-ink">
              {atStar.f2 ? atStar.f2.toFixed(4) : "—"}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-canvas p-4">
            <div className="text-xs font-medium text-ink-muted">Profit Lift vs tau=0.50</div>
            <div className="mt-1 font-mono text-xl font-bold text-success">
              {holdout.profit_lift_vs_050_usd !== undefined
                ? `+$${(holdout.profit_lift_vs_050_usd / 1e6).toFixed(2)}M`
                : "—"}
            </div>
            {atStar.profit_per_applicant !== undefined && at050.profit_per_applicant !== undefined ? (
              <div className="mt-0.5 text-xs text-ink-muted">
                ${atStar.profit_per_applicant.toFixed(2)} vs ${at050.profit_per_applicant.toFixed(2)} /app
              </div>
            ) : null}
          </div>
        </div>

        <div className="mt-6 overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                <th className="py-2.5 pr-4">Policy</th>
                <th className="py-2.5 px-3">Threshold</th>
                <th className="py-2.5 px-3">Precision</th>
                <th className="py-2.5 px-3">Recall</th>
                <th className="py-2.5 px-3">F2 Score</th>
                <th className="py-2.5 px-3">Approval Rate</th>
                <th className="py-2.5 pl-3 text-right">Net Portfolio Profit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-ink">
              <tr className="bg-blue-50/40 font-medium">
                <td className="py-3 pr-4">
                  <div className="flex items-center gap-2">
                    <span>Cost-Optimal Policy (tau*)</span>
                    <Badge variant="success">Recommended</Badge>
                  </div>
                </td>
                <td className="py-3 px-3 font-mono">{atStar.threshold?.toFixed(2) ?? "—"}</td>
                <td className="py-3 px-3 font-mono">{atStar.precision?.toFixed(4) ?? "—"}</td>
                <td className="py-3 px-3 font-mono">{atStar.recall?.toFixed(4) ?? "—"}</td>
                <td className="py-3 px-3 font-mono font-semibold text-accent">
                  {atStar.f2?.toFixed(4) ?? "—"}
                </td>
                <td className="py-3 px-3 font-mono">
                  {atStar.approval_rate ? `${(atStar.approval_rate * 100).toFixed(2)}%` : "—"}
                </td>
                <td className="py-3 pl-3 text-right font-mono font-semibold text-success">
                  {atStar.net_profit !== undefined ? `$${atStar.net_profit.toLocaleString()}` : "—"}
                </td>
              </tr>
              <tr>
                <td className="py-3 pr-4 text-ink-muted">Naive Default Cut-Off (0.50)</td>
                <td className="py-3 px-3 font-mono">{at050.threshold?.toFixed(2) ?? "—"}</td>
                <td className="py-3 px-3 font-mono">{at050.precision?.toFixed(4) ?? "—"}</td>
                <td className="py-3 px-3 font-mono">{at050.recall?.toFixed(4) ?? "—"}</td>
                <td className="py-3 px-3 font-mono">{at050.f2?.toFixed(4) ?? "—"}</td>
                <td className="py-3 px-3 font-mono">
                  {at050.approval_rate ? `${(at050.approval_rate * 100).toFixed(2)}%` : "—"}
                </td>
                <td className="py-3 pl-3 text-right font-mono">
                  {at050.net_profit !== undefined ? `$${at050.net_profit.toLocaleString()}` : "—"}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </Card>

      {cvRows.length > 0 ? (
        <Card>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle>5-Fold Stratified CV Model Comparison</CardTitle>
              <CardDescription>
                Ranked by out-of-fold Precision-Recall AUC across 120,000 training borrowers.
              </CardDescription>
            </div>
            <span className="text-xs font-medium text-ink-muted">StratifiedKFold (k = 5)</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                  <th className="py-2.5 pr-4">Model Family</th>
                  <th className="py-2.5 px-3">CV PR-AUC</th>
                  <th className="py-2.5 px-3">CV ROC-AUC</th>
                  <th className="py-2.5 px-3">CV Brier</th>
                  <th className="py-2.5 px-3">OOF tau*</th>
                  <th className="py-2.5 pl-3 text-right">OOF Profit / App</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-ink">
                {cvRows.map((row) => {
                  const isWinner = row.model === winnerName;
                  return (
                    <tr key={row.model} className={isWinner ? "bg-blue-50/40" : ""}>
                      <td className="py-3 pr-4">
                        <div className="flex items-center gap-2 font-medium">
                          <span>{row.model}</span>
                          {isWinner ? <Badge variant="accent">Winner</Badge> : null}
                        </div>
                        <div className="mt-1.5 h-1.5 w-44 overflow-hidden rounded-full bg-slate-200">
                          <div
                            className="h-full rounded-full bg-accent"
                            style={{ width: `${Math.min(100, row.cv_pr_auc * 200)}%` }}
                          />
                        </div>
                      </td>
                      <td className="py-3 px-3 font-mono font-semibold">{row.cv_pr_auc.toFixed(4)}</td>
                      <td className="py-3 px-3 font-mono">{row.cv_roc_auc.toFixed(4)}</td>
                      <td className="py-3 px-3 font-mono">{row.cv_brier.toFixed(4)}</td>
                      <td className="py-3 px-3 font-mono">{row.oof_tau_star.toFixed(2)}</td>
                      <td className="py-3 pl-3 text-right font-mono font-semibold text-success">
                        ${row.oof_profit_per_app_star.toFixed(2)}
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
