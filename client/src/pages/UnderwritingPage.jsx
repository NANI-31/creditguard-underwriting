import { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import ApplicationControls from "@/components/underwriting/ApplicationControls";
import AuditLogPanel from "@/components/underwriting/AuditLogPanel";
import BenchmarkDashboard from "@/components/underwriting/BenchmarkDashboard";
import DecisionSummary from "@/components/underwriting/DecisionSummary";
import PresetSelector from "@/components/underwriting/PresetSelector";
import offlineBundle from "@/data/presets.json";
import {
  fetchAuditLogs,
  fetchPresetsAndMetrics,
  scoreBorrowerApplication,
} from "@/lib/apiClient";
import { cn } from "@/lib/cn";

export default function UnderwritingPage() {
  const [activeView, setActiveView] = useState("simulator");
  const [presets, setPresets] = useState(offlineBundle.presets);
  const [activePresetId, setActivePresetId] = useState(offlineBundle.presets[0].id);
  const [application, setApplication] = useState(offlineBundle.presets[0].application);
  const [optimalTau, setOptimalTau] = useState(offlineBundle.optimal_threshold);
  const [thresholdTau, setThresholdTau] = useState(offlineBundle.optimal_threshold);
  const [metricsSummary, setMetricsSummary] = useState(offlineBundle.metrics_summary);
  const [scoringResult, setScoringResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [savingAudit, setSavingAudit] = useState(false);
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditData, setAuditData] = useState(null);

  const loadAuditLogs = () => {
    setAuditLoading(true);
    fetchAuditLogs(12).then((data) => {
      setAuditData(data);
      setAuditLoading(false);
    });
  };

  useEffect(() => {
    let active = true;
    fetchPresetsAndMetrics().then((data) => {
      if (!active) return;
      if (data.presets?.length) {
        setPresets(data.presets);
        setActivePresetId(data.presets[0].id);
        setApplication(data.presets[0].application);
      }
      if (data.optimal_threshold) {
        setOptimalTau(data.optimal_threshold);
        setThresholdTau(data.optimal_threshold);
      }
      if (data.metrics_summary && Object.keys(data.metrics_summary).length > 0) {
        setMetricsSummary(data.metrics_summary);
      }
    });
    loadAuditLogs();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    const timer = setTimeout(() => {
      scoreBorrowerApplication(application, thresholdTau).then((res) => {
        if (!cancelled) {
          setScoringResult(res);
          setLoading(false);
        }
      });
    }, 90);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [application, thresholdTau]);

  const handleSelectPreset = (preset) => {
    setActivePresetId(preset.id);
    setApplication({ ...preset.application });
  };

  const handleFieldChange = (field, value) => {
    setActivePresetId("");
    setApplication((prev) => ({
      ...prev,
      [field]: value,
    }));
  };

  const handlePersistDecision = async () => {
    setSavingAudit(true);
    try {
      const saved = await scoreBorrowerApplication(application, thresholdTau, true);
      setScoringResult(saved);
      if (saved.persisted_to_db) {
        loadAuditLogs();
      }
    } finally {
      setSavingAudit(false);
    }
  };

  const modelName = metricsSummary?.winning_model?.name || offlineBundle.model_name;
  const isApprove = scoringResult?.decision === "APPROVE";
  const pdFormatted = scoringResult
    ? `${(scoringResult.default_probability * 100).toFixed(2)}%`
    : "—";
  const netEv = scoringResult?.expected_profit_inr;
  const netEvFormatted =
    netEv !== undefined
      ? `${netEv >= 0 ? "+₹" : "-₹"}${Math.abs(netEv).toLocaleString("en-IN", {
          maximumFractionDigits: 0,
        })}`
      : "—";

  return (
    <AppShell
      activeView={activeView}
      onSelectView={setActiveView}
      optimalTau={optimalTau}
      modelName={modelName}
    >
      <div className="space-y-6">
        {activeView === "simulator" ? (
          <>
            {/* Executive Policy Header & 4-Tile KPI Strip */}
            <Card className="bg-surface">
              <div className="flex flex-wrap items-end justify-between gap-4 border-b border-stone-200/80 pb-5">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-widest text-accent">
                    Cost-Sensitive Policy Engine
                  </p>
                  <h1 className="mt-1 font-serif text-3xl tracking-tight text-ink sm:text-4xl">
                    Private Credit Underwriting Desk
                  </h1>
                  <p className="mt-1 text-sm text-ink-muted">
                    Calibrated consumer credit default evaluation and asymmetric expected-value underwriting.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="accent">Cost-Optimal Policy</Badge>
                  <span className="rounded-full border border-stone-200/90 bg-canvas px-3 py-1 font-mono text-xs font-medium tabular-nums text-ink-muted">
                    TN +₹12,000 · FN -₹50,000
                  </span>
                </div>
              </div>

              <div className="mt-5 grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-stone-200/90 bg-canvas p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                    Current Verdict
                  </div>
                  <div
                    className={cn(
                      "mt-1 font-serif text-2xl tracking-tight",
                      !scoringResult
                        ? "text-ink-muted"
                        : isApprove
                          ? "text-success"
                          : "text-danger",
                    )}
                  >
                    {scoringResult ? scoringResult.decision : "Scoring..."}
                  </div>
                  <div className="mt-1 text-xs text-ink-muted">
                    Tier: {scoringResult?.risk_tier ?? "—"}
                  </div>
                </div>

                <div className="rounded-xl border border-stone-200/90 bg-canvas p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                    Default Probability (PD %)
                  </div>
                  <div className="mt-1 font-mono text-2xl font-semibold tabular-nums text-ink">
                    {pdFormatted}
                  </div>
                  <div className="mt-1 font-mono text-xs tabular-nums text-ink-muted">
                    vs {(thresholdTau * 100).toFixed(0)}% active cut-off
                  </div>
                </div>

                <div className="rounded-xl border border-stone-200/90 bg-canvas p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                    Expected Net EV (₹)
                  </div>
                  <div
                    className={cn(
                      "mt-1 font-mono text-2xl font-semibold tabular-nums",
                      netEv === undefined
                        ? "text-ink-muted"
                        : netEv >= 0
                          ? "text-success"
                          : "text-danger",
                    )}
                  >
                    {netEvFormatted}
                  </div>
                  <div className="mt-1 text-xs text-ink-muted">Expected yield minus loss</div>
                </div>

                <div className="rounded-xl border border-stone-200/90 bg-elevated/60 p-4">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                    Policy Cut-Off (tau*)
                  </div>
                  <div className="mt-1 font-mono text-2xl font-semibold tabular-nums text-accent-strong">
                    tau* = {Number(optimalTau).toFixed(2)}
                  </div>
                  <div className="mt-1 font-mono text-xs tabular-nums text-ink-muted">
                    Active slider: {Number(thresholdTau).toFixed(2)}
                  </div>
                </div>
              </div>
            </Card>

            <PresetSelector
              presets={presets}
              activePresetId={activePresetId}
              onSelectPreset={handleSelectPreset}
            />

            {/* 12-Column Responsive Workbench */}
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="lg:col-span-5">
                <ApplicationControls
                  application={application}
                  thresholdTau={thresholdTau}
                  optimalTau={optimalTau}
                  onChangeField={handleFieldChange}
                  onChangeThreshold={setThresholdTau}
                />
              </div>
              <div className="lg:col-span-7">
                <DecisionSummary
                  result={scoringResult}
                  loading={loading}
                  savingAudit={savingAudit}
                  onPersistDecision={handlePersistDecision}
                />
              </div>
            </div>

            <AuditLogPanel
              auditData={auditData}
              loading={auditLoading}
              onRefresh={loadAuditLogs}
            />
          </>
        ) : (
          <>
            <Card>
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-widest text-accent">
                    Model Validation &amp; Unit Economics
                  </p>
                  <h1 className="mt-1 font-serif text-3xl tracking-tight text-ink sm:text-4xl">
                    CV &amp; Holdout Benchmarks
                  </h1>
                  <p className="mt-1 text-sm text-ink-muted">
                    5-fold stratified cross-validation comparison and untouched 20% holdout profit lift.
                  </p>
                </div>
                <Badge variant="success">30,000 Holdout Rows</Badge>
              </div>
            </Card>

            <BenchmarkDashboard metricsSummary={metricsSummary} />
          </>
        )}
      </div>
    </AppShell>
  );
}
