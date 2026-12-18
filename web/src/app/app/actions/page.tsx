"use client";

import { AppShell } from "@/components/app/AppShell";
import {
  formatInrExact,
  SIKKA_BASKETS,
  useSikkaAppState,
} from "@/lib/sikkaAppStore";

const SIP_DATES = [1, 5, 10, 15, 25];

export default function AppActionsPage() {
  const { state, hydrated, updateState } = useSikkaAppState();
  const basket = SIKKA_BASKETS[state.selectedBasket];

  const regularHoldings = state.holdings.filter((h) => h.planType === "REGULAR");
  const readyToSwitch = regularHoldings.filter((h) => h.exitLoadFree);
  const waitingExitLoad = regularHoldings.filter((h) => !h.exitLoadFree);

  const handleToggleRebalance = () => {
    if (state.rebalanceApprovedAt) {
      updateState({ rebalanceApprovedAt: null });
    } else {
      updateState({
        rebalanceApprovedAt: new Date().toLocaleTimeString("en-IN", {
          hour: "2-digit",
          minute: "2-digit",
        }),
      });
    }
  };

  if (!hydrated) {
    return (
      <AppShell title="Rebalance & Tax">
        <div className="space-y-8 animate-pulse">
          <div className="h-56 rounded-3xl bg-[#F7F7F2]" />
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7 h-64 rounded-3xl bg-[#F7F7F2]" />
            <div className="lg:col-span-5 h-64 rounded-3xl bg-[#F7F7F2]" />
          </div>
          <div className="h-44 rounded-3xl bg-[#F7F7F2]" />
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Rebalance, Switch & Tax"
      subtitle="Every order requires your explicit approval before execution."
    >
      {/* 1. Rebalance Card */}
      <section className="rounded-3xl bg-[#182418] p-6 sm:p-8 text-white space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-5">
          <div>
            <p className="text-xs text-[#9AA69A]">Quarterly portfolio check-in</p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-white">
              Align to Sikka {basket.name}
            </h2>
            <p className="mt-1.5 text-xs text-[#D4DAD2]">
              ₹0 exit load impact. Orders route strictly inside your own PAN folios.
            </p>
          </div>

          <button
            type="button"
            onClick={handleToggleRebalance}
            className={`rounded-full px-6 py-2.5 text-xs font-semibold transition-all cursor-pointer active:scale-[0.98] ${
              state.rebalanceApprovedAt
                ? "bg-[#16A34A] text-white"
                : "bg-[#DFF264] text-[#182418] hover:bg-[#e8f77e]"
            }`}
          >
            {state.rebalanceApprovedAt
              ? `Approved at ${state.rebalanceApprovedAt}`
              : "Approve rebalance"}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
          <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-4 sm:p-5 space-y-1.5">
            <span className="inline-block text-[#C68B4B] font-semibold">Trim (Regular plan)</span>
            <p className="font-semibold text-white">HDFC Top 100 Large Cap (Reg)</p>
            <p className="text-[#D4DAD2] tabular-nums">
              Switch ₹4,70,000 (Exit load ₹0)
            </p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-4 sm:p-5 space-y-1.5">
            <span className="inline-block text-[#DFF264] font-semibold">Top up (Direct core)</span>
            <p className="font-semibold text-white">Old Bridge Focused Equity (Dir)</p>
            <p className="text-[#D4DAD2] tabular-nums">
              Allocate ₹2,70,000 (TER 0.68%)
            </p>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-4 sm:p-5 space-y-1.5">
            <span className="inline-block text-[#DFF264] font-semibold">Top up (Stability)</span>
            <p className="font-semibold text-white">
              Edelweiss Nifty REITs &amp; Realty (Dir)
            </p>
            <p className="text-[#D4DAD2] tabular-nums">
              Allocate ₹2,00,000 (Diversifier)
            </p>
          </div>
        </div>
      </section>

      {/* 2. Regular -> Direct Switch Roadmap & Tax Harvest Grid */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 space-y-4">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-display text-lg font-semibold text-[#182418]">
              Regular to Direct switch queue
            </h2>
            <span className="text-xs font-semibold text-[#16A34A] tabular-nums">
              Save {formatInrExact(state.xray.annualCommissionDragInr)}/yr
            </span>
          </div>

          {regularHoldings.length === 0 ? (
            <p className="text-xs text-[#4E5C48] py-4">
              All your imported holdings are already in Direct plans.
            </p>
          ) : (
            <div className="space-y-3">
              {readyToSwitch.map((h) => (
                <div
                  key={h.id}
                  className="flex items-center justify-between gap-4 rounded-2xl border border-[#182418]/10 bg-[#F5FCEB] p-4 text-xs"
                >
                  <div>
                    <p className="font-semibold text-[#182418]">{h.name}</p>
                    <p className="mt-1 text-[#16A34A]">
                      Ready now, ₹0 exit load, ~0.95% lower TER
                    </p>
                  </div>
                  <span className="font-semibold text-[#182418] tabular-nums shrink-0">
                    {formatInrExact(h.marketValueInr)}
                  </span>
                </div>
              ))}
              {waitingExitLoad.map((h) => (
                <div
                  key={h.id}
                  className="flex items-center justify-between gap-4 rounded-2xl border border-[#182418]/10 bg-[#F7F7F2] p-4 text-xs"
                >
                  <div>
                    <p className="font-semibold text-[#182418]">{h.name}</p>
                    <p className="mt-1 text-[#C68B4B]">
                      Queued until 365-day exit load clears
                    </p>
                  </div>
                  <span className="font-semibold text-[#182418] tabular-nums shrink-0">
                    {formatInrExact(h.marketValueInr)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Tax Harvesting Card */}
        <div className="lg:col-span-5 rounded-3xl border border-[#182418]/10 bg-[#F7F7F2] p-6 sm:p-7 flex flex-col justify-between space-y-6">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold text-[#182418]">
                LTCG tax harvester
              </h2>
              <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-[#182418]">
                FY 2026–27
              </span>
            </div>
            <p className="text-xs leading-relaxed text-[#4E5C48]">
              Book up to <strong>₹1,25,000</strong> in long-term equity gains
              tax-free each financial year and step up your cost basis.
            </p>

            <div className="space-y-2 pt-2">
              <div className="flex justify-between text-xs font-medium">
                <span className="text-[#4E5C48]">Harvestable LTCG available</span>
                <span className="font-semibold text-[#182418] tabular-nums">
                  ₹1,12,000 / ₹1,25,000
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-white">
                <div className="h-full w-[89%] rounded-full bg-[#182418]" />
              </div>
              <p className="text-[11px] text-[#16A34A] font-medium">
                Estimated future tax saved: ₹14,000
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() =>
              updateState({ taxHarvestQueued: !state.taxHarvestQueued })
            }
            className={`w-full rounded-full py-3 text-xs font-semibold transition-all cursor-pointer active:scale-[0.98] ${
              state.taxHarvestQueued
                ? "bg-[#16A34A] text-white"
                : "bg-[#182418] text-[#DFF264] hover:bg-[#243A24]"
            }`}
          >
            {state.taxHarvestQueued
              ? "Tax harvest queued"
              : "Queue ₹1.12L tax-free harvest"}
          </button>
        </div>
      </section>

      {/* 3. Monthly SIP Controls */}
      <section className="rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-lg font-semibold text-[#182418]">
              Monthly SIP settings
            </h2>
            <p className="text-xs text-[#4E5C48]">
              Modify, step up, or pause anytime with zero penalties.
            </p>
          </div>
          <button
            type="button"
            onClick={() => updateState({ sipPaused: !state.sipPaused })}
            className={`rounded-full px-4 py-2 text-xs font-semibold border transition-all active:scale-[0.98] cursor-pointer ${
              state.sipPaused
                ? "border-[#16A34A] bg-[#F5FCEB] text-[#16A34A]"
                : "border-[#182418]/15 bg-[#F7F7F2] text-[#182418] hover:bg-[#ECEEE7]"
            }`}
          >
            {state.sipPaused ? "Resume monthly SIP" : "Pause SIP"}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <div>
            <div className="flex justify-between text-xs font-medium">
              <label htmlFor="sip-amount-range" className="text-[#4E5C48]">
                Monthly amount
              </label>
              <span className="font-display text-lg font-semibold text-[#182418] tabular-nums">
                {formatInrExact(state.monthlySipInr)}
              </span>
            </div>
            <input
              id="sip-amount-range"
              type="range"
              min={5000}
              max={500000}
              step={5000}
              value={state.monthlySipInr}
              onChange={(e) =>
                updateState({ monthlySipInr: Number(e.target.value) })
              }
              className="mt-3 w-full accent-[#182418] cursor-pointer"
            />
          </div>

          <div>
            <p className="text-xs font-medium text-[#4E5C48]">
              Preferred SIP date
            </p>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {SIP_DATES.map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => updateState({ sipDayOfMonth: d })}
                  className={`rounded-xl px-4 py-2 text-xs font-semibold cursor-pointer tabular-nums active:scale-[0.98] transition-all ${
                    state.sipDayOfMonth === d
                      ? "bg-[#182418] text-[#DFF264]"
                      : "bg-[#F7F7F2] text-[#4E5C48] hover:text-[#182418]"
                  }`}
                >
                  {d === 1 ? "1st" : `${d}th`}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>
    </AppShell>
  );
}
