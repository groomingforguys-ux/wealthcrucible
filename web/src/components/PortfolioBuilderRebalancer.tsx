"use client";

import { useState, useCallback } from "react";
import { ChevronRight, ChevronDown, AlertCircle, CheckCircle, X, RefreshCw } from "lucide-react";
import {
  buildPortfolio,
  computeRebalance,
  type PortfolioBuildRequest,
  type PortfolioBuildResponse,
  type SleeveAllocation,
  type RebalanceRequest,
  type RebalanceResponse,
  type RebalanceOrder,
  type HoldingInput,
} from "@/lib/sikkaApi";
import { formatINR } from "@/lib/sikkaApi";
import { MagneticButton } from "@/components/ui/Primitives";

/**
 * Base URL of the FastAPI backend.
 *
 * Local development falls back to http://localhost:8000. On AWS set
 * NEXT_PUBLIC_API_BASE_URL (e.g. https://sikkawealth.com) at build time.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "";

const RISK_OPTIONS = [
  { value: "conservative" as const, label: "Conservative", description: "Capital preservation, lower volatility" },
  { value: "moderate" as const, label: "Moderate", description: "Balanced growth with managed drawdown" },
  { value: "aggressive" as const, label: "Aggressive", description: "Higher growth, higher volatility tolerance" },
] as const;

const HORIZON_OPTIONS = [
  { value: 3, label: "3 Years", description: "Short-term goal" },
  { value: 5, label: "5 Years", description: "Medium-term goal" },
  { value: 7, label: "7 Years", description: "Medium-long term" },
  { value: 10, label: "10 Years", description: "Long-term wealth creation" },
  { value: 15, label: "15 Years", description: "Extended horizon" },
  { value: 20, label: "20+ Years", description: "Retirement / legacy" },
] as const;

const GOAL_OPTIONS = [
  "retirement",
  "wealth_creation",
  "emergency_fund",
  "child_education",
  "home_purchase",
  "tax_saving",
] as const;

const SLEEVE_DISPLAY_NAMES: Record<string, string> = {
  large_cap: "Large Cap Equity",
  mid_cap: "Mid Cap Equity",
  small_cap: "Small Cap Equity",
  flexi_cap: "Flexi Cap Equity",
  international: "International Equity",
  short_duration: "Short Duration Debt",
  corporate_bond: "Corporate Bond",
  gilt: "Gilt / Sovereign Debt",
  gold_etf: "Gold ETF",
};

const SLEEVE_CATEGORIES: Record<string, "equity" | "debt" | "gold"> = {
  large_cap: "equity",
  mid_cap: "equity",
  small_cap: "equity",
  flexi_cap: "equity",
  international: "equity",
  short_duration: "debt",
  corporate_bond: "debt",
  gilt: "debt",
  gold_etf: "gold",
};

const CATEGORY_COLORS: Record<"equity" | "debt" | "gold", string> = {
  equity: "#166534",
  debt: "#16230F",
  gold: "#9B4D1A",
};

const CATEGORY_BG: Record<"equity" | "debt" | "gold", string> = {
  equity: "#F5FCEB",
  debt: "#F7F7F2",
  gold: "#FEF7E8",
};

function SelectField({
  label,
  value,
  onChange,
  options,
  placeholder,
  className = "",
}: {
  label: string;
  value: string | number;
  onChange: (value: string | number) => void;
  options: { value: string | number; label: string; description?: string }[];
  placeholder?: string;
  className?: string;
}) {
  const handleChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const val = e.target.value;
    const numVal = Number(val);
    const finalVal = Number.isNaN(numVal) ? val : numVal;
    onChange(finalVal as string | number);
  };
  return (
    <div className={className}>
      <label className="block text-xs font-semibold text-[#16230F] mb-1.5">{label}</label>
      <select
        value={value}
        onChange={handleChange}
        className="w-full min-h-[44px] rounded-lg border border-[#16230F]/15 bg-white text-[#16230F] text-sm px-3 py-2 focus:outline-none focus:ring-2 focus:ring-[#DFF264] focus:border-transparent cursor-pointer"
      >
        {placeholder && <option value="" disabled>{placeholder}</option>}
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </div>
  );
}

function InputField({
  label,
  value,
  onChange,
  type = "number",
  placeholder,
  prefix = "₹",
  className = "",
}: {
  label: string;
  value: string | number;
  onChange: (value: string | number) => void;
  type?: "number" | "text";
  placeholder?: string;
  prefix?: string;
  className?: string;
}) {
  return (
    <div className={className}>
      <label className="block text-xs font-semibold text-[#16230F] mb-1.5">{label}</label>
      <div className="relative">
        {prefix && <span className="absolute left-3 top-1/2 -translate-y-1/2 text-[#5B6B54] text-sm">{prefix}</span>}
        <input
          type={type}
          value={value}
          onChange={(e) => onChange(e.target.value as string | number)}
          placeholder={placeholder}
          className={`w-full min-h-[44px] rounded-lg border border-[#16230F]/15 bg-white text-[#16230F] text-sm ${prefix ? "pl-8" : "px-3"} py-2 focus:outline-none focus:ring-2 focus:ring-[#DFF264] focus:border-transparent`}
          inputMode="numeric"
        />
      </div>
    </div>
  );
}

function Badge({ children, variant = "default" }: { children: React.ReactNode; variant?: "default" | "success" | "warning" | "info" }) {
  const variants = {
    default: "bg-[#16230F]/10 text-[#16230F]",
    success: "bg-[#166534]/15 text-[#166534] border border-[#166534]/30",
    warning: "bg-[#9B4D1A]/15 text-[#9B4D1A] border border-[#9B4D1A]/30",
    info: "bg-[#16230F]/10 text-[#16230F] border border-[#16230F]/15",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold ${variants[variant]}`}>
      {children}
    </span>
  );
}

function PortfolioBuilderTab({
  onPortfolioBuilt,
}: {
  onPortfolioBuilt: (response: PortfolioBuildResponse) => void;
}) {
  const [goal, setGoal] = useState<string>("wealth_creation");
  const [horizon, setHorizon] = useState<number>(10);
  const [risk, setRisk] = useState<"conservative" | "moderate" | "aggressive">("moderate");
  const [lumpSum, setLumpSum] = useState<string>("2500000");
  const [monthlySip, setMonthlySip] = useState<string>("100000");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PortfolioBuildResponse | null>(null);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const payload: PortfolioBuildRequest = {
        goal,
        horizon_years: horizon,
        risk_appetite: risk,
        lump_sum: Number(lumpSum.replace(/,/g, "")) || 0,
        monthly_sip: Number(monthlySip.replace(/,/g, "")) || 0,
      };

      const response = await buildPortfolio(payload, API_BASE_URL);
      setResult(response);
      onPortfolioBuilt(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to build portfolio");
    } finally {
      setLoading(false);
    }
  }, [goal, horizon, risk, lumpSum, monthlySip]);

  if (result) {
    return (
      <PortfolioBuildResult
        result={result}
        onReset={() => setResult(null)}
      />
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <SelectField
          label="Investment Goal"
          value={goal}
          onChange={(v) => setGoal(v as string)}
          options={GOAL_OPTIONS.map((g) => ({ value: g, label: g.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase()) }))}
        />

        <SelectField
          label="Time Horizon"
          value={horizon}
          onChange={(v) => setHorizon(v as number)}
          options={HORIZON_OPTIONS as unknown as { value: string | number; label: string; description?: string }[]}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {RISK_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            type="button"
            onClick={() => setRisk(opt.value)}
            className={`p-4 rounded-xl border-2 text-left transition-all ${
              risk === opt.value
                ? "border-[#166534] bg-[#F5FCEB]"
                : "border-[#16230F]/10 bg-white hover:border-[#16230F]/30"
            }`}
          >
            <div className="font-semibold text-[#16230F]">{opt.label}</div>
            <div className="text-xs text-[#5B6B54] mt-1">{opt.description}</div>
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-2">
        <InputField
          label="Lump Sum (INR)"
          value={lumpSum}
          onChange={(v) => setLumpSum(v as string)}
          placeholder="e.g., 2500000"
        />
        <InputField
          label="Monthly SIP (INR)"
          value={monthlySip}
          onChange={(v) => setMonthlySip(v as string)}
          placeholder="e.g., 100000"
        />
      </div>

      <MagneticButton
        type="submit"
        className="w-full min-h-[52px] bg-[#192811] text-[#F5FCEB] text-base font-semibold rounded-xl"
        showArrow
      >
        {loading ? "Building Portfolio..." : "Build Portfolio"}
      </MagneticButton>
    </form>
  );
}

function PortfolioBuildResult({
  result,
  onReset,
}: {
  result: PortfolioBuildResponse;
  onReset: () => void;
}) {
  const equitySleeves = result.sleeves.filter((s) => SLEEVE_CATEGORIES[s.sleeve] === "equity");
  const debtSleeves = result.sleeves.filter((s) => SLEEVE_CATEGORIES[s.sleeve] === "debt");
  const goldSleeves = result.sleeves.filter((s) => SLEEVE_CATEGORIES[s.sleeve] === "gold");

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Badge variant="success">{result.base_basket}</Badge>
            <Badge variant="info">{result.horizon_adjustment}</Badge>
          </div>
          <p className="text-sm text-[#5B6B54] mt-1">Your personalized portfolio allocation</p>
        </div>
        <MagneticButton
          onClick={onReset}
          className="text-sm text-[#5B6B54] bg-transparent hover:bg-[#16230F]/10 px-3 py-2 rounded-lg"
        >
          Build New Portfolio
        </MagneticButton>
      </div>

      {/* Asset Class Summary */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: "Equity", value: result.equity_pct, amount: result.total_capital_inr * result.equity_pct / 100, category: "equity" as const },
          { label: "Debt", value: result.debt_pct, amount: result.total_capital_inr * result.debt_pct / 100, category: "debt" as const },
          { label: "Gold", value: result.gold_pct, amount: result.total_capital_inr * result.gold_pct / 100, category: "gold" as const },
        ].map((item) => (
          <div
            key={item.label}
            className={`p-4 rounded-xl border ${CATEGORY_BG[item.category]} border-[${CATEGORY_COLORS[item.category]}]/20`}
          >
            <div className="text-xs font-semibold text-[#5B6B54]">{item.label}</div>
            <div className="text-2xl font-bold text-[${item.category === 'equity' ? '#166534' : item.category === 'debt' ? '#16230F' : '#9B4D1A'}] mt-1 tabular-nums">
              {item.value.toFixed(1)}%
            </div>
            <div className="text-sm text-[#5B6B54] mt-1 tabular-nums">{formatINR(item.amount)}</div>
          </div>
        ))}
      </div>

      {/* Sleeve Allocation Table */}
      <div className="rounded-xl border border-[#16230F]/10 bg-white overflow-hidden">
        <div className="px-4 py-3 border-b border-[#16230F]/10 bg-[#F7F7F2]">
          <h4 className="font-semibold text-[#16230F]">Sleeve-Level Allocation</h4>
        </div>
        <div className="divide-y divide-[#16230F]/10">
          <div className="grid grid-cols-[1fr_80px_100px_100px] px-4 py-3 text-xs font-semibold text-[#5B6B54] bg-[#F7F7F2]">
            <span>Sleeve</span>
            <span className="text-right">Weight %</span>
            <span className="text-right">Lump Sum</span>
            <span className="text-right">Monthly SIP</span>
          </div>
          {result.sleeves.map((sleeve, idx) => (
            <SleeveRow key={sleeve.sleeve} sleeve={sleeve} index={idx} />
          ))}
        </div>
      </div>

      {/* SEBI Disclaimer */}
      <div className="p-4 rounded-xl bg-[#F7F7F2] border border-[#16230F]/10">
        <p className="text-xs text-[#5B6B54]">{result.disclaimer}</p>
      </div>
    </div>
  );
}

function SleeveRow({ sleeve, index }: { sleeve: SleeveAllocation; index: number }) {
  const displayName = SLEEVE_DISPLAY_NAMES[sleeve.sleeve] || sleeve.sleeve;
  const category = SLEEVE_CATEGORIES[sleeve.sleeve] || "equity";
  const color = CATEGORY_COLORS[category];

  return (
    <div className={`px-4 py-3 grid grid-cols-[1fr_80px_100px_100px] items-center ${index % 2 === 0 ? "bg-white" : "bg-[#F7F7F2]"}`}>
      <div className="flex items-center gap-3">
        <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
        <span className="text-sm text-[#16230F] font-medium">{displayName}</span>
      </div>
      <div className="text-right tabular-nums text-sm font-semibold text-[#16230F]">{sleeve.target_weight_pct.toFixed(2)}%</div>
      <div className="text-right tabular-nums text-sm text-[#16230F]">{formatINR(sleeve.lump_sum_inr)}</div>
      <div className="text-right tabular-nums text-sm text-[#5B6B54]">{formatINR(sleeve.monthly_sip_inr)}</div>
    </div>
  );
}

function RebalancerTab({
  prefilledTargetWeights,
  prefilledHoldings,
}: {
  prefilledTargetWeights?: Record<string, number>;
  prefilledHoldings?: HoldingInput[];
}) {
  const [targetWeights, setTargetWeights] = useState<Record<string, number>>(prefilledTargetWeights || {});
  const [holdings, setHoldings] = useState<HoldingInput[]>(prefilledHoldings || []);
  const [driftBand, setDriftBand] = useState<string>("5.0");
  const [incomingSip, setIncomingSip] = useState<string>("0");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<RebalanceResponse | null>(null);
  const [addingHolding, setAddingHolding] = useState(false);
  const [newHolding, setNewHolding] = useState<Partial<HoldingInput>>({
    symbol: "",
    units: 0,
    avg_cost: 0,
    current_price: 0,
  });

  const handleAddHolding = useCallback(() => {
    if (newHolding.symbol && (newHolding.units ?? 0) > 0 && (newHolding.avg_cost ?? 0) > 0 && (newHolding.current_price ?? 0) > 0) {
      setHoldings([...holdings, newHolding as HoldingInput]);
      setNewHolding({ symbol: "", units: 0, avg_cost: 0, current_price: 0 });
      setAddingHolding(false);
    }
  }, [holdings, newHolding]);

  const handleRemoveHolding = useCallback((symbol: string) => {
    setHoldings(holdings.filter((h) => h.symbol !== symbol));
  }, [holdings]);

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    if (Object.keys(targetWeights).length === 0) {
      setError("Please add target weights or use prefilled values from Build tab");
      return;
    }
    if (holdings.length === 0) {
      setError("Please add current holdings");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const payload: RebalanceRequest = {
        target_weights: targetWeights,
        current_holdings: holdings,
        drift_band_pct: Number(driftBand) || 5.0,
        incoming_sip: Number(incomingSip.replace(/,/g, "")) || 0,
      };

      const response = await computeRebalance(payload, API_BASE_URL);
      setResult(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to compute rebalance");
    } finally {
      setLoading(false);
    }
  }, [targetWeights, holdings, driftBand, incomingSip]);

  if (result) {
    return (
      <RebalanceResult
        result={result}
        onReset={() => setResult(null)}
      />
    );
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Target Weights */}
      <div className="rounded-xl border border-[#16230F]/10 bg-white overflow-hidden">
        <div className="px-4 py-3 border-b border-[#16230F]/10 bg-[#F7F7F2] flex items-center justify-between">
          <h4 className="font-semibold text-[#16230F]">Target Weights (must sum to 100%)</h4>
          <div className="text-xs tabular-nums text-[#5B6B54]">
            Total: {Object.values(targetWeights).reduce((a, b) => a + b, 0).toFixed(2)}%
          </div>
        </div>
        <div className="p-4 space-y-3">
          {Object.entries(targetWeights).length === 0 ? (
            <div className="text-center py-8 text-[#5B6B54]">
              <p>No target weights set.</p>
              <p className="text-xs mt-1">Use the Build Portfolio tab to auto-populate, or add manually below.</p>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-[1fr_100px_40px] gap-3">
                {Object.entries(targetWeights).map(([symbol, weight]) => (
                  <div key={symbol} className="flex items-center gap-2">
                    <input
                      type="text"
                      value={symbol}
                      readOnly
                      className="flex-1 px-3 py-2 rounded-lg border border-[#16230F]/15 bg-[#F7F7F2] text-sm text-[#16230F]"
                    />
                    <input
                      type="number"
                      value={weight}
                      onChange={(e) => setTargetWeights({ ...targetWeights, [symbol]: Number(e.target.value) || 0 })}
                      min="0"
                      max="100"
                      step="0.1"
                      className="w-[100px] px-2 py-2 rounded-lg border border-[#16230F]/15 bg-white text-sm text-[#16230F] text-right tabular-nums"
                    />
                    <button
                      type="button"
                      onClick={() => {
                        const next = { ...targetWeights };
                        delete next[symbol];
                        setTargetWeights(next);
                      }}
                      className="w-8 h-8 rounded-lg border border-[#16230F]/15 bg-white text-[#5B6B54] hover:bg-red-50 hover:border-red-300 hover:text-red-600 flex items-center justify-center"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="text"
                  placeholder="Symbol (e.g., AMFI_152358)"
                  value={newHolding.symbol || ""}
                  onChange={(e) => setNewHolding({ ...newHolding, symbol: e.target.value })}
                  className="flex-1 px-3 py-2 rounded-lg border border-[#16230F]/15 bg-white text-sm text-[#16230F]"
                />
                <input
                  type="number"
                  placeholder="Weight %"
                  value={newHolding.units || ""}
                  onChange={(e) => setNewHolding({ ...newHolding, units: Number(e.target.value) || 0 })}
                  min="0"
                  max="100"
                  step="0.1"
                  className="w-[100px] px-2 py-2 rounded-lg border border-[#16230F]/15 bg-white text-sm text-[#16230F] text-right tabular-nums"
                />
                <button
                  type="button"
                  onClick={() => {
                    if (newHolding.symbol && (newHolding.units || 0) > 0) {
                      setTargetWeights({ ...targetWeights, [newHolding.symbol]: newHolding.units as number });
                      setNewHolding({ ...newHolding, symbol: "", units: 0 });
                    }
                  }}
                  className="px-4 py-2 rounded-lg border border-[#16230F]/15 bg-white text-sm text-[#16230F] hover:bg-[#F7F7F2]"
                >
                  Add
                </button>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Current Holdings */}
      <div className="rounded-xl border border-[#16230F]/10 bg-white overflow-hidden">
        <div className="px-4 py-3 border-b border-[#16230F]/10 bg-[#F7F7F2]">
          <h4 className="font-semibold text-[#16230F]">Current Holdings</h4>
        </div>
        <div className="p-4 space-y-3">
          {holdings.length === 0 ? (
            <div className="text-center py-8 text-[#5B6B54]">
              <p>No holdings added.</p>
              <p className="text-xs mt-1">Add your current positions to check drift.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {holdings.map((h, idx) => (
                <div key={`${h.symbol}-${idx}`} className="grid grid-cols-[1fr_80px_100px_100px_100px_40px] gap-3 items-center p-3 rounded-lg bg-[#F7F7F2]">
                  <div className="font-medium text-[#16230F] text-sm">{h.symbol}</div>
                  <div className="text-right tabular-nums text-sm text-[#16230F]">{h.units.toLocaleString()} units</div>
                  <div className="text-right tabular-nums text-sm text-[#5B6B54]">Avg: {formatINR(h.avg_cost)}</div>
                  <div className="text-right tabular-nums text-sm text-[#16230F]">CMP: {formatINR(h.current_price)}</div>
                  <div className="text-right tabular-nums text-sm font-semibold text-[#166534]">{formatINR(h.units * h.current_price)}</div>
                  <button
                    type="button"
                    onClick={() => handleRemoveHolding(h.symbol)}
                    className="w-8 h-8 rounded-lg border border-[#16230F]/15 bg-white text-[#5B6B54] hover:bg-red-50 hover:border-red-300 hover:text-red-600 flex items-center justify-center"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Add Holding Form */}
          <div className="pt-4 border-t border-[#16230F]/10">
            <h5 className="text-sm font-semibold text-[#16230F] mb-3">Add Holding</h5>
            <div className="grid grid-cols-[1fr_80px_100px_100px_40px] gap-3 items-end">
              <InputField
                label="Symbol"
                value={newHolding.symbol || ""}
                onChange={(v) => setNewHolding({ ...newHolding, symbol: String(v) })}
                type="text"
                placeholder="e.g., AMFI_152358"
              />
              <InputField
                label="Units"
                value={newHolding.units || ""}
                onChange={(v) => setNewHolding({ ...newHolding, units: Number(v) || 0 })}
                placeholder="e.g., 1000"
                prefix=""
              />
              <InputField
                label="Avg Cost"
                value={newHolding.avg_cost || ""}
                onChange={(v) => setNewHolding({ ...newHolding, avg_cost: Number(v) || 0 })}
                placeholder="e.g., 120.5"
              />
              <InputField
                label="Current Price"
                value={newHolding.current_price || ""}
                onChange={(v) => setNewHolding({ ...newHolding, current_price: Number(v) || 0 })}
                placeholder="e.g., 135.2"
              />
              <button
                type="button"
                onClick={handleAddHolding}
                className="h-[44px] px-4 rounded-lg bg-[#192811] text-[#F5FCEB] text-sm font-semibold"
              >
                Add
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Rebalance Settings */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <InputField
          label="Drift Band (%)"
          value={driftBand}
          onChange={(v) => setDriftBand(v as string)}
          placeholder="5.0"
          prefix=""
        />
        <InputField
          label="Incoming SIP (INR)"
          value={incomingSip}
          onChange={(v) => setIncomingSip(v as string)}
          placeholder="0"
        />
      </div>

      <MagneticButton
        type="submit"
        className="w-full min-h-[52px] bg-[#192811] text-[#F5FCEB] text-base font-semibold rounded-xl"
        showArrow
      >
        {loading ? "Computing Rebalance..." : "Check Rebalance"}
      </MagneticButton>
    </form>
  );
}

function RebalanceResult({
  result,
  onReset,
}: {
  result: RebalanceResponse;
  onReset: () => void;
}) {
  const statusColor = result.needs_rebalance ? "#9B4D1A" : "#166534";
  const statusBg = result.needs_rebalance ? "#FEF7E8" : "#F5FCEB";
  const statusBorder = result.needs_rebalance ? "#9B4D1A" : "#166534";

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className={`p-4 rounded-xl border ${statusBg} border-[${statusBorder}]/30 flex items-center gap-3`}>
          <span className={`w-2.5 h-2.5 rounded-full`} style={{ backgroundColor: statusColor }} />
          <div>
            <div className="font-semibold text-[#16230F]" style={{ color: statusColor }}>
              {result.needs_rebalance ? "Rebalance Required" : "Within Band"}
            </div>
            <div className="text-xs text-[#5B6B54]">
              Drift band: {result.orders.length > 0 ? "exceeded" : "not exceeded"}
            </div>
          </div>
        </div>
        <MagneticButton
          onClick={onReset}
          className="text-sm text-[#5B6B54] bg-transparent hover:bg-[#16230F]/10 px-3 py-2 rounded-lg"
        >
          Run New Check
        </MagneticButton>
      </div>

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard label="Portfolio Value" value={formatINR(result.total_portfolio_value)} />
        <MetricCard label="Cash Deployed" value={formatINR(result.cash_deployed_inr)} variant="success" />
        <MetricCard label="Cash Remaining" value={formatINR(result.cash_remaining_inr)} />
        <MetricCard label="Est. Turnover" value={`${result.estimated_turnover_pct.toFixed(2)}%`} />
        <MetricCard label="Est. Cost" value={`${result.estimated_cost_bps.toFixed(1)} bps`} variant="info" />
      </div>

      {/* BUY/SELL Order Table */}
      {result.orders.length > 0 && (
        <div className="rounded-xl border border-[#16230F]/10 bg-white overflow-hidden">
          <div className="px-4 py-3 border-b border-[#16230F]/10 bg-[#F7F7F2]">
            <h4 className="font-semibold text-[#16230F]">Rebalance Orders</h4>
          </div>
          <div className="divide-y divide-[#16230F]/10">
            <div className="grid grid-cols-[1fr_80px_100px_100px_100px_100px] px-4 py-3 text-xs font-semibold text-[#5B6B54] bg-[#F7F7F2]">
              <span>Symbol</span>
              <span className="text-center">Action</span>
              <span className="text-right">Amount (INR)</span>
              <span className="text-right">Units</span>
              <span className="text-right">Current %</span>
              <span className="text-right">Target %</span>
            </div>
            {result.orders.map((order, idx) => (
              <div
                key={`${order.symbol}-${order.action}-${idx}`}
                className={`px-4 py-3 grid grid-cols-[1fr_80px_100px_100px_100px_100px] items-center ${idx % 2 === 0 ? "bg-white" : "bg-[#F7F7F2]"}`}
              >
                <span className="text-sm font-medium text-[#16230F]">{order.symbol}</span>
                <span className={`text-center px-2 py-1 rounded-full text-xs font-semibold ${
                  order.action === "BUY"
                    ? "bg-[#166534]/15 text-[#166534]"
                    : "bg-[#9B4D1A]/15 text-[#9B4D1A]"
                }`}>
                  {order.action}
                </span>
                <span className="text-right tabular-nums text-sm text-[#16230F]">{formatINR(order.amount_inr)}</span>
                <span className="text-right tabular-nums text-sm text-[#5B6B54]">{order.units.toLocaleString(undefined, { minimumFractionDigits: 4, maximumFractionDigits: 4 })}</span>
                <span className="text-right tabular-nums text-sm text-[#5B6B54]">{order.current_weight_pct.toFixed(2)}%</span>
                <span className="text-right tabular-nums text-sm font-semibold text-[#16230F]">{order.target_weight_pct.toFixed(2)}%</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Post-Rebalance Weights */}
      <div className="rounded-xl border border-[#16230F]/10 bg-white overflow-hidden">
        <div className="px-4 py-3 border-b border-[#16230F]/10 bg-[#F7F7F2]">
          <h4 className="font-semibold text-[#16230F]">Post-Rebalance Weights</h4>
        </div>
        <div className="p-4 grid grid-cols-2 md:grid-cols-4 gap-3">
          {Object.entries(result.post_rebalance_weights)
            .sort((a, b) => b[1] - a[1])
            .map(([symbol, weight]) => (
              <div key={symbol} className="p-3 rounded-lg bg-[#F7F7F2]">
                <div className="text-xs text-[#5B6B54]">{symbol}</div>
                <div className="text-lg font-semibold text-[#16230F] tabular-nums">{weight.toFixed(2)}%</div>
              </div>
            ))}
        </div>
      </div>

      {/* Drift Details */}
      <details className="rounded-xl border border-[#16230F]/10 bg-white">
        <summary className="px-4 py-3 font-medium text-[#16230F] cursor-pointer flex items-center justify-between">
          <span>Drift Analysis (per symbol)</span>
          <ChevronDown className="w-4 h-4 text-[#5B6B54]" />
        </summary>
        <div className="px-4 pb-4 divide-y divide-[#16230F]/10">
          {Object.entries(result.drift_details)
            .sort((a, b) => Math.abs(b[1].drift_pct) - Math.abs(a[1].drift_pct))
            .map(([symbol, detail]) => (
              <div key={symbol} className="px-4 py-3 grid grid-cols-[1fr_100px_100px_100px_100px] items-center">
                <span className="font-medium text-[#16230F]">{symbol}</span>
                <span className="text-right tabular-nums text-sm text-[#5B6B54]">{detail.current_weight_pct.toFixed(2)}%</span>
                <span className="text-right tabular-nums text-sm text-[#16230F]">{detail.target_weight_pct.toFixed(2)}%</span>
                <span className={`text-right tabular-nums text-sm font-semibold ${detail.drift_pct > 0 ? "text-[#9B4D1A]" : "text-[#166534]"}`}>
                  {detail.drift_pct > 0 ? "+" : ""}{detail.drift_pct.toFixed(2)}%
                </span>
                <Badge variant={detail.within_band ? "success" : "warning"}>
                  {detail.within_band ? "Within Band" : "Rebalance Required"}
                </Badge>
              </div>
            ))}
        </div>
      </details>
    </div>
  );
}

function MetricCard({ label, value, variant = "default" }: { label: string; value: string; variant?: "default" | "success" | "info" }) {
  const variants = {
    default: "bg-white",
    success: "bg-[#F5FCEB]",
    info: "bg-[#FEF7E8]",
  };
  return (
    <div className={`p-4 rounded-xl border border-[#16230F]/10 ${variants[variant]}`}>
      <div className="text-xs text-[#5B6B54]">{label}</div>
      <div className="text-lg font-bold text-[#16230F] tabular-nums mt-1">{value}</div>
    </div>
  );
}

export default function PortfolioBuilderRebalancer() {
  const [activeTab, setActiveTab] = useState<"build" | "rebalance">("build");
  const [builtPortfolio, setBuiltPortfolio] = useState<PortfolioBuildResponse | null>(null);

  const handlePortfolioBuilt = useCallback((response: PortfolioBuildResponse) => {
    setBuiltPortfolio(response);
    setActiveTab("rebalance");
  }, []);

  const prefilledTargetWeights = builtPortfolio
    ? Object.fromEntries(
        builtPortfolio.sleeves.map((s) => [s.sleeve, s.target_weight_pct])
      )
    : {};
  // Note: The rebalancer expects symbol-level weights, not sleeve-level.
  // In practice, you'd map sleeves to actual fund symbols.
  // For now, we'll pass the sleeve weights as a starting point.

  return (
    <div className="rounded-2xl border border-[#16230F]/10 bg-white overflow-hidden">
      {/* Tab Header */}
      <div className="flex border-b border-[#16230F]/10 bg-[#F7F7F2]">
        <button
          onClick={() => setActiveTab("build")}
          className={`flex-1 py-4 px-6 text-center font-semibold text-sm transition-colors ${
            activeTab === "build"
              ? "text-[#192811] bg-white border-b-2 border-[#192811]"
              : "text-[#5B6B54] hover:text-[#16230F]"
          }`}
        >
          Build Portfolio
        </button>
        <button
          onClick={() => setActiveTab("rebalance")}
          className={`flex-1 py-4 px-6 text-center font-semibold text-sm transition-colors ${
            activeTab === "rebalance"
              ? "text-[#192811] bg-white border-b-2 border-[#192811]"
              : "text-[#5B6B54] hover:text-[#16230F]"
          }`}
        >
          Rebalance Check
        </button>
      </div>

      {/* Tab Content */}
      <div className="p-6 space-y-6">
        {activeTab === "build" ? (
          <PortfolioBuilderTab onPortfolioBuilt={handlePortfolioBuilt} />
        ) : (
          <RebalancerTab
            prefilledTargetWeights={prefilledTargetWeights}
            prefilledHoldings={[]}
          />
        )}
      </div>
    </div>
  );
}