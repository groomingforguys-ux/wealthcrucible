"use client";

import { useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/app/AppShell";
import {
  formatInrCompact,
  formatInrExact,
  useSikkaAppState,
  type FamilyMember,
} from "@/lib/sikkaAppStore";

const RELATIONS: FamilyMember["relation"][] = [
  "Spouse",
  "Father",
  "Mother",
  "Sibling",
  "Child",
];

export default function AppFamilyPage() {
  const { state, hydrated, updateState, resetState } = useSikkaAppState();
  const [name, setName] = useState("");
  const [relation, setRelation] = useState<FamilyMember["relation"]>("Spouse");
  const [valueLakhs, setValueLakhs] = useState("10");

  const selfValue =
    state.holdings.length > 0
      ? state.holdings.reduce((a, h) => a + h.marketValueInr, 0)
      : state.portfolioValueInr;

  const familyTotal = state.familyMembers.reduce(
    (a, m) => a + m.portfolioValueInr,
    0
  );
  const householdNetWorth = selfValue + familyTotal;

  const handleAddMember = (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = name.trim();
    const numLakhs = Math.max(1, Number(valueLakhs) || 5);
    if (!cleaned) return;

    const newMember: FamilyMember = {
      id: `fam-${Date.now()}`,
      name: cleaned,
      relation,
      portfolioValueInr: Math.round(numLakhs * 100000),
      regularPlanPct: 40,
      xirrPct: 12.1,
    };
    updateState({
      familyMembers: [...state.familyMembers, newMember],
    });
    setName("");
    setValueLakhs("10");
  };

  const handleRemoveMember = (id: string) => {
    updateState({
      familyMembers: state.familyMembers.filter((m) => m.id !== id),
    });
  };

  if (!hydrated) {
    return (
      <AppShell title="Family & PAN">
        <div className="space-y-8 animate-pulse">
          <div className="h-36 rounded-3xl bg-[#F7F7F2]" />
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7 h-64 rounded-3xl bg-[#F7F7F2]" />
            <div className="lg:col-span-5 h-64 rounded-3xl bg-[#F7F7F2]" />
          </div>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell
      title="Family & PAN"
      subtitle="Track spouse and parents' portfolios together while keeping every PAN separate."
    >
      {/* Household Net Worth Banner */}
      <section className="rounded-3xl bg-[#182418] p-6 sm:p-8 text-white flex flex-wrap items-center justify-between gap-6">
        <div>
          <p className="text-xs text-[#9AA69A]">Combined household net worth</p>
          <p className="mt-1.5 font-display text-4xl font-semibold text-white tabular-nums">
            {formatInrExact(householdNetWorth)}
          </p>
          <p className="mt-1.5 text-xs text-[#DFF264]">
            {state.familyMembers.length + 1} linked PANs with zero pooled accounts
          </p>
        </div>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="rounded-2xl bg-white/[0.06] px-4 py-3.5">
            <p className="text-[#9AA69A]">Your portfolio</p>
            <p className="mt-1 font-semibold text-white tabular-nums">
              {formatInrCompact(selfValue)}
            </p>
          </div>
          <div className="rounded-2xl bg-white/[0.06] px-4 py-3.5">
            <p className="text-[#9AA69A]">Family members</p>
            <p className="mt-1 font-semibold text-white tabular-nums">
              {formatInrCompact(familyTotal)}
            </p>
          </div>
        </div>
      </section>

      {/* Family Members List + Add Member Form */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 space-y-4">
          <h2 className="font-display text-lg font-semibold text-[#182418]">
            Linked household portfolios
          </h2>

          <div className="divide-y divide-[#182418]/8">
            {/* Primary Self Row */}
            <div className="flex items-center justify-between py-3.5">
              <div>
                <p className="text-sm font-semibold text-[#182418]">
                  {state.userName || "Primary member"}{" "}
                  <span className="ml-1.5 rounded-full bg-[#F5FCEB] px-2 py-0.5 text-[10px] font-semibold text-[#16A34A]">
                    Primary
                  </span>
                </p>
                <p className="mt-0.5 text-xs text-[#6B756B] capitalize">
                  {state.selectedBasket} plan, risk {state.riskScore}/100
                </p>
              </div>
              <span className="text-sm font-semibold text-[#182418] tabular-nums">
                {formatInrExact(selfValue)}
              </span>
            </div>

            {state.familyMembers.map((m) => (
              <div
                key={m.id}
                className="flex items-center justify-between gap-3 py-3.5"
              >
                <div>
                  <p className="text-sm font-semibold text-[#182418]">
                    {m.name}{" "}
                    <span className="ml-1.5 text-xs font-normal text-[#6B756B]">
                      ({m.relation})
                    </span>
                  </p>
                  <p className="mt-0.5 text-xs text-[#6B756B] tabular-nums">
                    {m.regularPlanPct}% Regular, est. XIRR {m.xirrPct}%
                  </p>
                </div>
                <div className="flex items-center gap-4">
                  <span className="text-sm font-semibold text-[#182418] tabular-nums">
                    {formatInrExact(m.portfolioValueInr)}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleRemoveMember(m.id)}
                    className="text-xs text-[#6B756B] hover:text-[#182418] cursor-pointer"
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Add Family Member Form */}
        <form
          onSubmit={handleAddMember}
          className="lg:col-span-5 rounded-3xl border border-[#182418]/10 bg-[#F7F7F2] p-6 sm:p-7 space-y-4"
        >
          <h2 className="font-display text-lg font-semibold text-[#182418]">
            Add a family member
          </h2>
          <div>
            <label htmlFor="fam-name" className="block text-xs font-medium text-[#4E5C48]">
              Name
            </label>
            <input
              id="fam-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Ananya"
              required
              className="mt-1.5 w-full rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 text-xs text-[#182418] focus:border-[#182418] focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="fam-relation" className="block text-xs font-medium text-[#4E5C48]">
                Relation
              </label>
              <select
                id="fam-relation"
                value={relation}
                onChange={(e) =>
                  setRelation(e.target.value as FamilyMember["relation"])
                }
                className="mt-1.5 w-full rounded-xl border border-[#182418]/15 bg-white px-3 py-2.5 text-xs text-[#182418] focus:border-[#182418] focus:outline-none"
              >
                {RELATIONS.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="fam-value" className="block text-xs font-medium text-[#4E5C48]">
                Portfolio (₹ Lakhs)
              </label>
              <input
                id="fam-value"
                type="number"
                min={1}
                max={1000}
                value={valueLakhs}
                onChange={(e) => setValueLakhs(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-[#182418]/15 bg-white px-3.5 py-2.5 text-xs text-[#182418] focus:border-[#182418] focus:outline-none tabular-nums"
              />
            </div>
          </div>

          <button
            type="submit"
            className="w-full rounded-full bg-[#182418] py-2.5 text-xs font-semibold text-[#DFF264] hover:bg-[#243A24] active:scale-[0.98] transition-all cursor-pointer"
          >
            Add to household view
          </button>
        </form>
      </section>

      {/* Account Controls */}
      <section className="rounded-3xl border border-[#182418]/10 bg-white p-6 sm:p-7 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-base font-semibold text-[#182418]">
            Custody &amp; profile controls
          </h2>
          <p className="mt-1 text-xs text-[#4E5C48]">
            Direct mutual funds held in your own PAN with zero distributor trail commissions.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            href="/onboarding"
            className="rounded-full border border-[#182418]/15 px-4 py-2 text-xs font-semibold text-[#182418] hover:bg-[#F7F7F2] active:scale-[0.98] transition-all"
          >
            Update onboarding
          </Link>
          <button
            type="button"
            onClick={resetState}
            className="rounded-full border border-[#C68B4B]/40 px-4 py-2 text-xs font-semibold text-[#9A5B13] hover:bg-[#FFF8F0] active:scale-[0.98] transition-all cursor-pointer"
          >
            Reset sample data
          </button>
        </div>
      </section>
    </AppShell>
  );
}
