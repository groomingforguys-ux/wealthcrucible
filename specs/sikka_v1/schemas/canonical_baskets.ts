/**
 * TypeScript types for the canonical 3-basket Sikka Wealth schema (`specs/sikka_v1/baskets.json`).
 */

export type CanonicalBasketId = "aggressive" | "balanced" | "conservative";

export type CanonicalSleeveId =
  | "core_equity"
  | "small_cap_satellite"
  | "ballast"
  | "real_assets"
  | "diversifier"
  | "yield";

export type ExecutionRail = "MF_AMFI" | "DEMAT_EXCHANGE";

export type TaxRegime =
  | "EQUITY_112A"
  | "NON_EQUITY_FOF_24M"
  | "SPECIFIED_DEBT_50AA"
  | "LISTED_INVIT_12M";

export interface CanonicalInstrument {
  id: string;
  name: string;
  sleeve: CanonicalSleeveId;
  amfi_code: number | null;
  nse_symbol: string | null;
  rail: ExecutionRail;
  tax_regime: TaxRegime;
  inception_date: string;
}

export interface CanonicalBasket {
  id: CanonicalBasketId;
  name: string;
  purpose: string;
  equity_target_pct: number;
  typical_holding_period_years_min: number;
  rebalance_cadence: "annual" | "quarterly" | "monthly";
  drift_band_pct_points: number;
  allocations: Record<string, number>;
}

export interface CanonicalBasketsContract {
  schema_version: "sikka.baskets.canonical.v1";
  methodology_version: string;
  as_of: string;
  weight_unit: "percent_of_basket";
  instruments: CanonicalInstrument[];
  baskets: CanonicalBasket[];
}
