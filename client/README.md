# CreditGuard Client — Razorpay Blade UI Guide

React + Vite + Tailwind CSS v4 frontend for the **CreditGuard** cost-sensitive consumer credit underwriting simulator and benchmark explorer.

---

## Component Architecture

```rust
client/
├── index.html                           # Inter + JetBrains Mono fonts, light Blade canvas body
├── package.json                         # React 18, Vite 6, Tailwind v4 (@tailwindcss/vite), Axios
├── vite.config.js                       # Vite + @tailwindcss/vite + '@' -> './src' alias
└── src/
    ├── index.css                        # Tailwind v4 @import + @theme Blade tokens + custom scrollbars
    ├── main.jsx                         # StrictMode + ErrorBoundary root mount
    ├── App.jsx                          # Renders UnderwritingPage
    ├── config/
    │   └── env.js                       # API_BASE_URL (defaults to http://127.0.0.1:8000)
    ├── data/
    │   └── presets.json                 # Offline borrower archetypes & holdout metrics fallback
    ├── lib/
    │   ├── apiClient.js                 # Axios client (/health, /presets, /score-application) + fallback
    │   └── cn.js                        # clsx + tailwind-merge class utility
    ├── components/
    │   ├── ui/
    │   │   ├── Badge.jsx                # Status & risk-tier badges (11px uppercase)
    │   │   ├── Button.jsx               # Primary, secondary, subtle, danger & ghost buttons
    │   │   └── Card.jsx                 # Surface cards, CardTitle & CardDescription
    │   ├── common/
    │   │   ├── ErrorBoundary.jsx        # Graceful React crash recovery card
    │   │   └── WarmupBanner.jsx         # /health probe alerting when backend is waking/offline
    │   ├── layout/
    │   │   └── AppShell.jsx             # Fixed 240px navy sidebar, mobile drawer, stable viewport
    │   └── underwriting/
    │       ├── PresetSelector.jsx       # 3 canonical borrower archetype buttons
    │       ├── ApplicationControls.jsx  # Income, DTI, utilization, delinquency & tau controls
    │       ├── DecisionSummary.jsx      # APPROVE/DECLINE verdict, PD bar, expected EV & drivers
    │       └── BenchmarkDashboard.jsx   # Untouched 20% holdout & 5-fold CV comparison tables
    └── pages/
        └── UnderwritingPage.jsx         # Switches between Simulator and CV & Holdout Benchmarks
```

---

## Design Tokens & Layout Conventions

| Token / Pattern | Value | Usage |
| :--- | :--- | :--- |
| `--color-canvas` / `--color-surface` | `#f4f6fb` / `#ffffff` | Light workspace background and elevated card surfaces |
| `--color-navy` / `--color-navy-light` | `#071a33` / `#0e294b` | Fixed `240px` left sidebar and active navigation state |
| `--color-accent` | `#2563eb` | Primary CTA buttons, focus rings, and active simulator controls |
| `--color-success` / `--color-warning` / `--color-danger` | `#059669` / `#d97706` / `#e11d48` | Approval verdicts, risk tiers, and expected loss indicators |
| Typography Scale | `text-2xl` / `text-sm` / `text-xs` / `text-[11px]` | Page titles, body & table cells, captions, and compact badges |

---

## Running & Building (Inside `client/`)

```rust
# 1. Install dependencies
npm install

# 2. Start Vite dev server on http://localhost:5173
npm run dev

# 3. Create optimized production bundle in dist/
npm run build
```
