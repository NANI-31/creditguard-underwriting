import axios from "axios";
import { API_BASE_URL } from "@/config/env";
import offlineBundle from "@/data/presets.json";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 3500,
  headers: {
    "Content-Type": "application/json",
  },
});

function estimateOfflineRisk(application, thresholdTau) {
  const util = Number(application.revolving_utilization || 0);
  const dti = Number(application.debt_ratio || 0);
  const income = Number(application.monthly_income ?? 5000);
  const age = Number(application.age || 40);
  const p30 = Number(application.past_due_30_59 || 0);
  const p60 = Number(application.past_due_60_89 || 0);
  const p90 = Number(application.past_due_90_plus || 0);

  const logit =
    -3.75 +
    1.85 * Math.min(util, 1.8) +
    0.75 * Math.min(dti, 2.0) +
    0.72 * p30 +
    1.05 * p60 +
    1.45 * p90 -
    0.018 * Math.max(age - 25, 0) -
    0.22 * Math.log1p(income / 1000);

  const pd = Math.max(0.002, Math.min(0.985, 1 / (1 + Math.exp(-logit))));
  const tau = Number(thresholdTau ?? offlineBundle.optimal_threshold ?? 0.17);
  const decision = pd >= tau ? "DECLINE" : "APPROVE";

  let riskTier = "PRIME";
  if (pd >= 0.3) riskTier = "HIGH_RISK";
  else if (pd >= 0.15) riskTier = "SUBPRIME";
  else if (pd >= 0.06) riskTier = "STANDARD";

  const unitYield = offlineBundle.unit_economics?.unit_yield_tn_inr ?? 12000;
  const unitLoss = offlineBundle.unit_economics?.unit_loss_fn_inr ?? 50000;
  const expectedYield = (1 - pd) * unitYield;
  const expectedLoss = pd * unitLoss;
  const expectedProfit = expectedYield - expectedLoss;

  const drivers = [];
  if (p90 > 0) drivers.push(`Severe 90+ day delinquency count: ${p90}`);
  if (p60 > 0) drivers.push(`Recent 60-89 day delinquency count: ${p60}`);
  if (p30 > 0) drivers.push(`30-59 day past-due incidents: ${p30}`);
  if (util > 0.75) drivers.push(`High revolving credit utilization (${Math.round(util * 100)}%)`);
  if (dti > 0.5) drivers.push(`Elevated debt-to-income ratio (${dti.toFixed(2)})`);
  if (drivers.length === 0) {
    drivers.push("Clean 24-month payment history and balanced credit utilization");
  }

  return {
    default_probability: Number(pd.toFixed(6)),
    threshold_used: Number(tau.toFixed(4)),
    optimal_threshold: Number(offlineBundle.optimal_threshold ?? 0.2),
    decision,
    risk_tier: riskTier,
    expected_profit_inr: Number(expectedProfit.toFixed(2)),
    expected_loss_inr: Number(expectedLoss.toFixed(2)),
    expected_yield_inr: Number(expectedYield.toFixed(2)),
    model_name: `${offlineBundle.model_name} (Offline Fallback)`,
    key_risk_drivers: drivers.slice(0, 4),
    source: "offline",
  };
}

export async function checkBackendHealth() {
  const res = await apiClient.get("/health");
  return res.data;
}

export async function fetchPresetsAndMetrics() {
  try {
    const res = await apiClient.get("/presets");
    return {
      ...res.data,
      source: "api",
    };
  } catch {
    return {
      ...offlineBundle,
      source: "offline",
    };
  }
}

export async function scoreBorrowerApplication(application, thresholdTau, persist = false) {
  const payload = {
    ...application,
    threshold_tau: thresholdTau,
  };
  try {
    const res = await apiClient.post("/score-application", payload, {
      params: { persist },
    });
    return {
      ...res.data,
      source: "api",
    };
  } catch {
    return estimateOfflineRisk(application, thresholdTau);
  }
}

export async function fetchAuditLogs(limit = 12) {
  try {
    const res = await apiClient.get("/audit-logs", { params: { limit } });
    return res.data;
  } catch {
    return {
      mysql_connected: false,
      db_backend: "offline",
      database: "creditguard",
      total_logged: 0,
      logs: [],
    };
  }
}
