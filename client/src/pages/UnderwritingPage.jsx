import { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import ApplicationControls from "@/components/underwriting/ApplicationControls";
import BenchmarkDashboard from "@/components/underwriting/BenchmarkDashboard";
import DecisionSummary from "@/components/underwriting/DecisionSummary";
import PresetSelector from "@/components/underwriting/PresetSelector";
import offlineBundle from "@/data/presets.json";
import { fetchPresetsAndMetrics, scoreBorrowerApplication } from "@/lib/apiClient";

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
      if (data.metrics_summary) {
        setMetricsSummary(data.metrics_summary);
      }
    });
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

  const modelName = metricsSummary?.winning_model?.name || offlineBundle.model_name;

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
            <Card>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-accent">
                    Cost-Sensitive Policy Engine
                  </p>
                  <h1 className="mt-1 text-2xl font-bold tracking-tight text-ink">
                    Underwriting Simulator
                  </h1>
                  <p className="mt-1 text-sm text-ink-muted">
                    Consumer credit default prediction and expected-loss underwriting simulator.
                  </p>
                </div>
                <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-canvas px-3 py-2 text-sm">
                  <span className="text-ink-muted">Optimal Cut-Off:</span>
                  <span className="font-mono font-bold text-ink">tau* = {optimalTau.toFixed(2)}</span>
                  <Badge variant="accent">Cost-Optimal</Badge>
                </div>
              </div>
            </Card>

            <PresetSelector
              presets={presets}
              activePresetId={activePresetId}
              onSelectPreset={handleSelectPreset}
            />

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <ApplicationControls
                application={application}
                thresholdTau={thresholdTau}
                optimalTau={optimalTau}
                onChangeField={handleFieldChange}
                onChangeThreshold={setThresholdTau}
              />
              <DecisionSummary result={scoringResult} loading={loading} />
            </div>
          </>
        ) : (
          <>
            <Card>
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-accent">
                    Model Validation &amp; Economics
                  </p>
                  <h1 className="mt-1 text-2xl font-bold tracking-tight text-ink">
                    CV &amp; Holdout Benchmarks
                  </h1>
                  <p className="mt-1 text-sm text-ink-muted">
                    5-fold stratified cross-validation comparison and untouched 20% holdout lift.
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
