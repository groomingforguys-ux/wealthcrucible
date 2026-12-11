/**
 * Sikka V1 canonical JSON contracts.
 *
 * These types intentionally use the JSON/Pydantic snake_case field names. They are
 * specification types, not a drop-in replacement for the legacy SHIELD/CORE/EDGE
 * UI types. API adapters must map legacy basket IDs and weight units explicitly.
 * No target/projected return fields exist by design.
 */

export type BasketId = "aggressive" | "balanced" | "conservative";
export type SleeveId =
  | "core_equity"
  | "small_cap_satellite"
  | "ballast"
  | "real_assets"
  | "diversifier"
  | "yield";
export type FactorId = "value" | "growth" | "quality" | "momentum" | "low_volatility";
export type FundId =
  | "old_bridge_focused"
  | "bajaj_finserv_flexi_cap"
  | "abakkus_flexi_cap"
  | "parag_parikh_flexi_cap"
  | "icici_prudential_dividend_yield"
  | "dsp_small_cap"
  | "bandhan_small_cap"
  | "groww_small_cap"
  | "kotak_arbitrage"
  | "axis_income_plus_arbitrage_passive_fof"
  | "edelweiss_nifty_reits_and_realty_index"
  | "mirae_asset_gold_silver_passive_fof"
  | "raajmarg_invit";
export type FiveYearExceptionFundId =
  | "old_bridge_focused"
  | "abakkus_flexi_cap"
  | "axis_income_plus_arbitrage_passive_fof"
  | "edelweiss_nifty_reits_and_realty_index"
  | "mirae_asset_gold_silver_passive_fof";

export type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue };

export interface SourceDocument {
  id: "doc_1" | "doc_2";
  file: string;
  sha256: string;
}

export interface BasketWeights extends Record<BasketId, number> {}

export interface Scope {
  included_instruments: string;
  direct_plans_growth_option_only_for_mutual_funds: boolean;
  separate_25_stock_folio_excluded: true;
  separate_25_stock_folio: {
    included_in_basket_weights: false;
    stock_count: 25;
    standalone_equity_weight_pct: 100;
  };
  required_total_weight_per_basket: 100;
  weight_representation: string;
}

export interface ConstructionRules {
  minimum_fund_weight_pct: number;
  maximum_fund_weight_pct: number;
  weight_step_pct: number;
  ballast_single_fund_maximum_weight_pct: number;
  minimum_funds_per_basket: number;
  maximum_funds_per_basket: number;
  direct_growth_only: boolean;
  avoid_duplicate_amc_where_possible: boolean;
  removal_trigger_required_for_every_fund: boolean;
  look_through_equity_rule: string;
}

export interface SleeveMix extends Record<SleeveId, number> {}
export interface FactorWeights extends Record<FactorId, number> {}

export interface BasketRebalancing {
  formal_rebalance_cadence: "annual";
  full_review_cadence: "quarterly";
  check_cadence: string;
  cash_flow_cadence: string;
  default_sleeve_band_pct_points: number | null;
  equity_band_pct_points: number;
  equity_band_is_hard: boolean;
  sleeve_band_overrides_pct_points: Partial<Record<SleeveId, number>>;
  special_rules: string[];
}

export interface BasketCaps {
  single_sector_pct: number;
  supersector_pct: number;
  max_pair_overlap_pct: 40;
}

export interface Basket {
  id: BasketId;
  name: string;
  internal_only: true;
  equity_target_pct: number;
  equity_target_is_approximate: true;
  look_through_equity_pct: number;
  look_through_equity_is_approximate: true;
  look_through_basis: string;
  look_through_deviation_action_threshold_pct_points: 5;
  typical_holding_period_years_min: number;
  typical_holding_period_label: string;
  purpose: string;
  drawdown_expectation: {
    severity: string;
    description: string;
    numeric_pct: null;
  };
  sleeve_mix_pct: SleeveMix;
  factor_weights_pct: FactorWeights;
  fund_count: 9;
  fund_weights: Partial<Record<FundId, number>>;
  total_weight: 100;
  rebalancing: BasketRebalancing;
  caps: BasketCaps;
}

export interface Holding {
  name: string;
  weight_pct: number;
}

export interface ExitLoad {
  rate_pct: number;
  within_days: number;
  text: string;
}

export interface TaxTreatment {
  code: string;
  classification: string;
  summary: string;
  investor_slab_rate_applies: boolean;
  holding_period_independent: boolean;
  all_holding_periods_rate_type: "investor_slab" | "not_applicable";
  short_term_rate_type: "fixed" | "investor_slab" | "not_applicable";
  short_term_rate_pct: number | null;
  short_term_max_months: number | null;
  long_term_rate_type: "fixed" | "not_applicable";
  long_term_rate_pct: number | null;
  long_term_after_months: number | null;
  annual_ltcg_exemption_inr: number | null;
  indexation: boolean | null;
  distributions_by_component: boolean;
  acquisition_date_condition: string | null;
  notes: string[];
  source_pages: string[];
  override_applied: boolean;
}

export interface RemovalTrigger {
  id: string;
  metric: string;
  operator: string | null;
  threshold: number | null;
  unit: string | null;
  window_periods: number | null;
  window_unit: "days" | "months" | "quarters" | "years" | null;
  consecutive: boolean | null;
  qualifier: string | null;
  action: string;
}

export interface OverlapWarning {
  type: string;
  shared_holdings: string[];
  other_fund_ids: FundId[];
  note: string;
}

export interface DeskFactorEntry {
  read: string | null;
  rationale: string | null;
}

export interface AdditionalDeskRead {
  factor: string;
  read: string;
  rationale: string;
}

export interface DeskFactorRead extends Record<FactorId, DeskFactorEntry> {
  additional: AdditionalDeskRead[];
}

export interface Fund {
  id: FundId;
  name: string;
  amc: string | null;
  sleeve: SleeveId;
  category: string;
  benchmark: string | null;
  launch_date: string | null;
  aum_crore: number | null;
  expense_ratio_direct_pct: number | null;
  exit_load: ExitLoad | null;
  managers: string[] | null;
  top_5_holdings: Holding[] | null;
  weights_by_basket: BasketWeights;
  tax_treatment: TaxTreatment;
  removal_triggers: RemovalTrigger[];
  overlap_warnings: OverlapWarning[];
  desk_factor_read: DeskFactorRead;
  is_five_year_gate_exception: boolean;
  five_year_gate_note: string;
  additional_disclosures: Record<string, JsonValue>;
}

export interface BacktestProxyStub {
  proxy_index: null;
  status: "unassigned";
  notes: string;
}

export interface AppendixD {
  internal_only: true;
  as_of: string;
  source: string;
  current_basket_lineup: Record<BasketId, FundId[]>;
  current_weights_by_fund: Record<FundId, BasketWeights>;
  total_weight_by_basket: Record<BasketId, 100>;
  public_export: "forbidden";
}

export interface PublicExportPolicy {
  default_deny: true;
  appendix_d_allowed: false;
  current_weights_and_lineup_allowed: false;
  required_export_action: string;
  excluded_json_pointers: string[];
}

export interface DataGap {
  id: string;
  affected_fund_ids: FundId[];
  issue: string;
}

export interface BasketsV1 {
  schema_version: "sikka.baskets.v1";
  methodology_version: "1.0";
  document_date: string;
  weights_as_of: string;
  weight_unit: "percent_of_basket";
  internal_only: true;
  source_documents: SourceDocument[];
  scope: Scope;
  construction_rules: ConstructionRules;
  baskets: Basket[];
  funds: Fund[];
  backtest_proxy_map: Record<FiveYearExceptionFundId, BacktestProxyStub>;
  appendix_d: AppendixD;
  public_export_policy: PublicExportPolicy;
  tax_caveat: string;
  data_gaps_and_ambiguities: DataGap[];
}

export interface GateOutput {
  count: number | null;
  min_count: number | null;
  max_count: number | null;
  current_count: number | null;
  unit: string;
  approximate: boolean;
  status: string;
}

export interface Gate {
  gate: number;
  id: string;
  question: string;
  rule: {
    summary: string;
    criteria: string[];
    parameters: Record<string, JsonValue>;
  };
  output: GateOutput;
  failure_mode_caught: string;
  ui: {
    label: string;
    count_display: string;
    failure_copy: string;
  };
  backend: {
    rule_id: string;
    evaluation_mode: "deterministic";
    on_failure: string;
    on_missing_data: string;
    audit_fields: string[];
  };
}

export interface FactorMetric {
  id: string;
  definition: string;
  data_source: string;
  direction: string;
  distortion_treatment: string;
}

export interface FactorFamily {
  id: FactorId;
  purpose: string;
  sector_neutral: boolean;
  scoring_role: string;
  fund_level_aggregation: string[];
  metrics: FactorMetric[];
  hard_guards: string[];
}

export interface RuleEvent {
  id: string;
  metric: string;
  operator: string;
  threshold: number | null;
  unit: string | null;
  window_periods: number | null;
  window_unit: "days" | "months" | "quarters" | "years" | null;
  action: string;
  automatic_trade: boolean;
  qualifier: string | null;
}

export interface Supersector {
  id: string;
  sectors: string[];
  drivers: string;
  behaviour: string;
}

export interface MethodologyRulesV1 {
  schema_version: "sikka.methodology_rules.v1";
  methodology_version: "1.0";
  document_date: string;
  internal_only: true;
  source_documents: SourceDocument[];
  data_integrity: {
    unknown_field_policy: string;
    no_fabrication: true;
    no_missing_metric_imputation: true;
    weights_unit: "percent";
    basket_total_weight_pct: 100;
    separate_25_stock_folio_excluded: true;
    appendix_d_internal_only: true;
    axis_tax_override: {
      fund_id: "axis_income_plus_arbitrage_passive_fof";
      treatment: string;
      authoritative_sources: string[];
      ignored_source: string;
    };
    desk_factor_reads: string;
  };
  funnel_display: {
    counts: [1800, 650, 190, 20, 13, 3];
    labels: string[];
    approximate_stages: number[];
    note: string;
  };
  gates: Gate[];
  factor_families: FactorFamily[];
  composite_scoring: {
    peer_group_order: string[];
    orientation: string;
    winsorization: {
      lower_percentile: 2.5;
      upper_percentile: 97.5;
      within_peer_group: true;
    };
    standardisation: string;
    sector_neutrality_flags: Record<FactorId, boolean>;
    low_volatility_rule: string;
    missing_data: string;
    stability_window_quarters: 8;
    drift_window_quarters: 4;
    holdings_ratio_average_disclosures: 12;
    factor_weights_source: string;
    fixed_weights: true;
    optimizer_may_fit_weights_on_evaluation_history: false;
    macro_signals_in_selection_score: false;
  };
  garp_hard_filters: {
    pe_ratio: { operator: "<="; threshold: 50; earnings_condition: string };
    peg_ratio: { operator: "<"; threshold: 2; growth_definition: string };
    value_quality_growth_guard: string;
    sole_reason_to_own: false;
    limitations: string;
  };
  supersector_map: {
    supersectors: Supersector[];
    classification_rule: string;
    multi_mapping_policy: string;
    known_ambiguity: string;
  };
  basket_caps: Array<BasketCaps & { basket_id: BasketId }>;
  sector_rules: {
    benchmark_deviation_explanation_threshold_pct_points: 3;
    fund_sector_drift_flag_pct_points: 10;
    fund_sector_drift_window_years: 1;
    fund_sector_average_quarters: 4;
    overlap_measure: string;
    pair_overlap_breach_action: string;
  };
  construction: {
    sleeves: SleeveId[];
    minimum_fund_weight_pct: 5;
    maximum_fund_weight_pct: 15;
    weight_step_pct: 2.5;
    ballast_single_fund_maximum_weight_pct: 20;
    minimum_funds_per_basket: 8;
    maximum_funds_per_basket: 9;
    direct_plan_growth_only: true;
    avoid_duplicate_amc_where_avoidable: true;
    removal_trigger_required: true;
    separate_25_stock_folio_included: false;
  };
  rebalancing: {
    mechanism_priority: Array<{ order: number; mechanism: "cash_flow" | "band" | "calendar"; rule: string }>;
    band_unit: "absolute_percentage_points_from_target";
    execution_sequence: Array<{ order: number; id: string; rule: string }>;
    max_rebalances_per_quarter: 1;
    stress_event_exception: true;
    stress_exception_condition: string;
    fund_level_review_triggers: RuleEvent[];
    basket_rules: Array<{
      basket_id: BasketId;
      formal_rebalance: string;
      check: string;
      cash_flow: string;
      equity_band_pct_points: number;
      default_sleeve_band_pct_points: number | null;
      sleeve_overrides_pct_points: Partial<Record<SleeveId, number>>;
      special_rule: string;
    }>;
    prohibited: string[];
  };
  smart_sip: {
    base_instalment_invested_every_month: true;
    valuation_history_years: 5;
    valuation_reference: string;
    allocation_input: string;
    quintile_multipliers: Array<{
      quintile: number;
      label: string;
      min_multiplier: number;
      max_multiplier: number;
      exact_multiplier: number | null;
    }>;
    range_resolution_rule: null;
    range_fallback: string;
    applies_to_new_money_only: true;
    never_sells: true;
    never_borrows: true;
    allocation_order: string;
    annual_multiplier_cap_inr: null;
    annual_cap_rule: string;
    emergency_buffer_guardrail: {
      cash_below_agreed_emergency_buffer_multiplier: 1;
      emergency_buffer_inr: null;
      overrides_valuation: true;
    };
    variable_component_can_pause_independently: true;
  };
  smart_events: {
    events: RuleEvent[];
    no_forecasting: true;
    top_up_requires_available_cash_and_below_target_basket: true;
    never_triggers_equity_sale_to_cash: true;
    de_risking_owner: string;
    client_action_authority: string;
  };
  smart_top_up: {
    allocation_order: string;
    amount_rule: string;
    annual_top_up_cap_inr: null;
    large_deviation_threshold_pct_points: 5;
    large_deviation_operator: ">";
    large_deviation_tranches: 3;
    large_deviation_tranche_fraction: number;
    tranche_allocation_rule: string;
    deployment_window_days: 90;
    at_once_if_client_prefers: true;
    small_deviation_action: string;
    only_existing_basket_funds: true;
    skip_fund_under_review: true;
    skip_sleeve_above_band: true;
    client_choice_recorded: true;
  };
  smart_flow_guardrails: {
    no_leverage_derivatives_borrowing_or_margin: true;
    log_fields: string[];
    opt_in_required: true;
    one_page_explanation_required: true;
    client_can_pause_without_conversation: true;
    missing_input_default: "do_nothing_and_notify";
    features_may_change_basket_composition: false;
    composition_change_owner: string;
  };
  transition: {
    inventory_required_before_recommendation: true;
    inventory_fields: string[];
    bucket_taxonomy: Array<{ id: "keep_at_target" | "keep_but_cap" | "run_down" | "exit" | "outside_model"; test: string; action: string }>;
    legacy_fund_matching_rule: string;
    new_money_builds_target_first: true;
    harvest_losses_first: true;
    spread_gains_across_financial_years: true;
    respect_twelve_month_boundary: true;
    exit_load_waiting_rule: string;
    never_break_lock_in: true;
    usual_execution_window_days: 90;
    execution_window_is_typical_not_hardcoded: true;
    tax_budget_inr_required_before_first_sale: true;
    progress_metric: string;
    stop_condition: string;
    client_disclosure: string[];
  };
  tax_loss_harvesting: {
    lot_level: true;
    steps: string[];
    replacement_may_be_same_fund: false;
    same_scheme_round_trip_prohibited: true;
    economic_reason_required_even_without_tax: true;
    harvest_must_pass_funnel: true;
    set_off: { short_term_losses: string; long_term_losses: string };
    carry_forward_years: 8;
    timely_filing_required: true;
    client_ca_confirmation_required: true;
    annual_calendar: Array<{ period: string; action: string }>;
    individual_tax_liability_computed_by_methodology: false;
  };
  testing_rules: {
    evidence_levels: string[];
    levels_1_or_2_may_be_presented_as_basket_or_firm_performance: false;
    level_3_requirements: string[];
    holdings_lag_days: 40;
    dead_fund_register_required: true;
    all_costs_required: string[];
    out_of_sample_period_fixed_in_advance: true;
    start_end_dates_fixed_before_run: true;
    specification_count_recorded: true;
    capacity_analysis_required: true;
    benchmark_fixed_per_sleeve: true;
    newey_west_overlapping_horizon_adjustment: true;
    hypothetical_caveat_same_type_size_as_result: true;
    required_test_note_fields: string[];
  };
  public_language: {
    future_returns: {
      allowed: false;
      includes_assumption_based_illustrations: true;
      includes_tables_and_charts: true;
      validation: string;
    };
    self_calculated_public_ratings_rankings_or_risk_adjusted_metrics: {
      allowed: false;
      recognized_verification_agency_required: true;
      backtest_may_be_presented_as_rating: false;
    };
    historical_performance: {
      required_fields: string[];
      all_fields_must_be_adjacent_to_claim: true;
      outperformance_requires_comparison_period_and_benchmark_in_same_sentence: true;
      mandatory_warning: string;
      standard_warning_concept: string;
    };
    backtests: {
      default_visibility: "internal_research";
      external_compliance_review_required: true;
      simulation_disclaimer_required: true;
      mandatory_disclaimer: string;
      required_assumptions: string[];
      hypothetical_caveat_same_type_size_as_result: true;
      unlabelled_equity_curve_allowed: false;
    };
    allowlist: string[];
    blocklist: string[];
    case_insensitive_phrase_screen: string[];
    advertisement_governance: {
      post_issuance_filing_working_days: 3;
      prior_clearance_generally_required: false;
      celebrity_endorsement_prior_clearance_required: true;
      compliance_owner: string;
    };
    export_controls: {
      appendix_d_public_export_allowed: false;
      current_weights_and_lineup_public_export_allowed: false;
      default_export_mode: "deny";
      required_validator: string;
    };
    validation_error_codes: Record<string, string>;
  };
  governance: {
    method_owner: string;
    review_frequency: "annual";
    selection_cycle_review: "quarterly";
    no_mid_cycle_parameter_change_except_recorded_data_error: true;
    old_versions_archived: true;
    deviation_register_required: true;
    model_max_months_since_validation: 12;
    annual_data_audit_required: true;
  };
  open_parameters: Array<{
    id: string;
    issue: string;
    fallback: string;
    required_resolution: string;
  }>;
}

function requireRule(condition: boolean, message: string): void {
  if (!condition) throw new Error(`Sikka V1 validation failed: ${message}`);
}

function sum(values: number[]): number {
  return values.reduce((total, value) => total + value, 0);
}

/** Runtime structural and financial-invariant checks for parsed baskets_v1.json. */
export function validateBasketsV1(value: unknown): asserts value is BasketsV1 {
  requireRule(typeof value === "object" && value !== null, "basket root must be an object");
  const root = value as BasketsV1;
  requireRule(root.schema_version === "sikka.baskets.v1", "wrong basket schema version");
  requireRule(root.internal_only === true && root.appendix_d.internal_only === true, "internal payload boundary missing");
  requireRule(root.public_export_policy.default_deny === true, "public export must default to deny");
  requireRule(root.scope.separate_25_stock_folio_excluded === true, "25-stock folio must be excluded");
  requireRule(root.baskets.length === 3, "exactly three baskets are required");
  requireRule(root.funds.length === 13, "exactly thirteen unique instruments are required");
  requireRule(new Set(root.funds.map((fund) => fund.id)).size === 13, "fund IDs must be unique");

  const fundsById = new Map(root.funds.map((fund) => [fund.id, fund]));
  const expectedBaskets: BasketId[] = ["aggressive", "balanced", "conservative"];
  for (const basketId of expectedBaskets) {
    const basket = root.baskets.find((item) => item.id === basketId);
    requireRule(Boolean(basket), `missing ${basketId} basket`);
    if (!basket) continue;
    requireRule(basket.fund_count === 9 && Object.keys(basket.fund_weights).length === 9, `${basketId} must contain nine funds`);
    requireRule(sum(Object.values(basket.fund_weights)) === 100 && basket.total_weight === 100, `${basketId} weights must equal exactly 100.0`);
    requireRule(sum(Object.values(basket.sleeve_mix_pct)) === 100, `${basketId} sleeve mix must equal 100.0`);
    requireRule(sum(Object.values(basket.factor_weights_pct)) === 100, `${basketId} factor weights must equal 100.0`);
    for (const [fundId, weight] of Object.entries(basket.fund_weights) as Array<[FundId, number]>) {
      const fund = fundsById.get(fundId);
      requireRule(Boolean(fund), `${basketId} references unknown ${fundId}`);
      requireRule(fund?.weights_by_basket[basketId] === weight, `${basketId}/${fundId} duplicated weights disagree`);
      const maximumWeight = fund?.sleeve === "ballast" ? 20 : 15;
      requireRule(weight >= 5 && weight <= maximumWeight && weight % 2.5 === 0, `${basketId}/${fundId} violates weight bands or step`);
    }
    for (const fund of root.funds) {
      const expected = fund.weights_by_basket[basketId];
      requireRule((expected > 0) === (basket.fund_weights[fund.id] !== undefined), `${basketId}/${fund.id} lineup mismatch`);
    }
  }

  for (const fund of root.funds) {
    requireRule(fund.removal_triggers.length > 0, `${fund.id} needs a removal trigger`);
    requireRule(fund.top_5_holdings === null || fund.top_5_holdings.length <= 5, `${fund.id} has more than five holdings`);
  }
  const exceptionIds = root.funds.filter((fund) => fund.is_five_year_gate_exception).map((fund) => fund.id).sort();
  requireRule(exceptionIds.length === 5, "exactly five gate exceptions are required");
  requireRule(JSON.stringify(Object.keys(root.backtest_proxy_map).sort()) === JSON.stringify(exceptionIds), "proxy map must exactly match gate exceptions");
  requireRule(Object.values(root.backtest_proxy_map).every((proxy) => proxy.proxy_index === null), "all V1 proxy stubs must remain null until populated by quant");
  const axis = fundsById.get("axis_income_plus_arbitrage_passive_fof");
  requireRule(axis?.tax_treatment.code === "specified_mutual_fund", "Axis tax override missing");
  requireRule(axis?.tax_treatment.holding_period_independent === true && axis.tax_treatment.all_holding_periods_rate_type === "investor_slab", "Axis must use slab rate regardless of holding period");
}

/** Runtime V1 constants and compliance checks for parsed methodology_rules_v1.json. */
export function validateMethodologyRulesV1(value: unknown): asserts value is MethodologyRulesV1 {
  requireRule(typeof value === "object" && value !== null, "methodology root must be an object");
  const root = value as MethodologyRulesV1;
  requireRule(root.schema_version === "sikka.methodology_rules.v1", "wrong methodology schema version");
  requireRule(root.gates.length === 7 && root.gates.every((gate, index) => gate.gate === index + 1), "seven ordered gates are required");
  requireRule(root.factor_families.length === 5, "five factor families are required");
  requireRule(root.supersector_map.supersectors.length === 6, "six supersectors are required");
  requireRule(root.composite_scoring.winsorization.lower_percentile === 2.5 && root.composite_scoring.winsorization.upper_percentile === 97.5, "winsorization bounds changed");
  requireRule(root.garp_hard_filters.pe_ratio.threshold === 50 && root.garp_hard_filters.peg_ratio.threshold === 2, "GARP filters changed");
  requireRule(root.rebalancing.mechanism_priority.map((item) => item.mechanism).join(",") === "cash_flow,band,calendar", "rebalance priority changed");
  requireRule(root.rebalancing.max_rebalances_per_quarter === 1, "quarterly rebalance cap changed");
  requireRule(root.smart_top_up.large_deviation_tranches === 3 && root.smart_top_up.deployment_window_days === 90, "top-up tranche rule changed");
  requireRule(root.transition.bucket_taxonomy.map((bucket) => bucket.id).join(",") === "keep_at_target,keep_but_cap,run_down,exit,outside_model", "transition taxonomy changed");
  requireRule(root.public_language.future_returns.allowed === false, "future-return copy must remain blocked");
  requireRule(root.public_language.self_calculated_public_ratings_rankings_or_risk_adjusted_metrics.allowed === false, "self-calculated public ratings must remain blocked");
  requireRule(root.public_language.backtests.simulation_disclaimer_required === true, "simulation disclaimer is mandatory");
  requireRule(root.public_language.export_controls.default_export_mode === "deny", "public export must default to deny");
}
