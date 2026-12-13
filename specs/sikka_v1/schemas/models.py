"""Pydantic v2 validators for the canonical Sikka V1 JSON specifications.

JSON field names are deliberately identical to the TypeScript contract. Models are
frozen and reject unknown keys. Percentages use the 0–100 scale; portfolio weights
are never silently converted to decimal fractions.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

BasketId = Literal["aggressive", "balanced", "conservative"]
SleeveId = Literal[
    "core_equity", "small_cap_satellite", "ballast", "real_assets", "diversifier", "yield"
]
FactorId = Literal["value", "growth", "quality", "momentum", "low_volatility"]
FundId = Literal[
    "old_bridge_focused",
    "bajaj_finserv_flexi_cap",
    "abakkus_flexi_cap",
    "parag_parikh_flexi_cap",
    "icici_prudential_dividend_yield",
    "dsp_small_cap",
    "bandhan_small_cap",
    "groww_small_cap",
    "kotak_arbitrage",
    "axis_income_plus_arbitrage_passive_fof",
    "edelweiss_nifty_reits_and_realty_index",
    "mirae_asset_gold_silver_passive_fof",
    "raajmarg_invit",
]
WindowUnit = Literal["days", "months", "quarters", "years"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_assignment=True)


def exact_sum(values: list[float] | tuple[float, ...]) -> Decimal:
    return sum((Decimal(str(value)) for value in values), Decimal("0"))


class SourceDocument(StrictModel):
    id: Literal["doc_1", "doc_2"]
    file: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class Separate25StockFolio(StrictModel):
    included_in_basket_weights: Literal[False]
    stock_count: Literal[25]
    standalone_equity_weight_pct: Literal[100.0]


class Scope(StrictModel):
    included_instruments: str
    direct_plans_growth_option_only_for_mutual_funds: Literal[True]
    separate_25_stock_folio_excluded: Literal[True]
    separate_25_stock_folio: Separate25StockFolio
    required_total_weight_per_basket: Literal[100.0]
    weight_representation: str


class ConstructionRules(StrictModel):
    minimum_fund_weight_pct: float = Field(gt=0)
    maximum_fund_weight_pct: float = Field(gt=0)
    weight_step_pct: float = Field(gt=0)
    ballast_single_fund_maximum_weight_pct: float = Field(gt=0)
    minimum_funds_per_basket: int = Field(ge=1)
    maximum_funds_per_basket: int = Field(ge=1)
    direct_growth_only: bool
    avoid_duplicate_amc_where_possible: bool
    removal_trigger_required_for_every_fund: bool
    look_through_equity_rule: str


class SleeveMix(StrictModel):
    core_equity: float = Field(ge=0, le=100)
    small_cap_satellite: float = Field(ge=0, le=100)
    ballast: float = Field(ge=0, le=100)
    real_assets: float = Field(ge=0, le=100)
    diversifier: float = Field(ge=0, le=100)
    yield_: float = Field(alias="yield", ge=0, le=100)

    def values(self) -> list[float]:
        return [
            self.core_equity,
            self.small_cap_satellite,
            self.ballast,
            self.real_assets,
            self.diversifier,
            self.yield_,
        ]


class FactorWeights(StrictModel):
    value: float = Field(ge=0, le=100)
    growth: float = Field(ge=0, le=100)
    quality: float = Field(ge=0, le=100)
    momentum: float = Field(ge=0, le=100)
    low_volatility: float = Field(ge=0, le=100)

    def values(self) -> list[float]:
        return [self.value, self.growth, self.quality, self.momentum, self.low_volatility]


class BasketRebalancing(StrictModel):
    formal_rebalance_cadence: Literal["annual"]
    full_review_cadence: Literal["quarterly"]
    check_cadence: str
    cash_flow_cadence: str
    default_sleeve_band_pct_points: float | None = Field(default=None, gt=0)
    equity_band_pct_points: float = Field(gt=0)
    equity_band_is_hard: bool
    sleeve_band_overrides_pct_points: dict[SleeveId, float]
    special_rules: list[str]


class BasketCaps(StrictModel):
    single_sector_pct: float = Field(gt=0, le=100)
    supersector_pct: float = Field(gt=0, le=100)
    max_pair_overlap_pct: Literal[40.0]


class DrawdownExpectation(StrictModel):
    severity: str
    description: str
    numeric_pct: None


class Basket(StrictModel):
    id: BasketId
    name: str
    internal_only: Literal[True]
    equity_target_pct: float = Field(ge=0, le=100)
    equity_target_is_approximate: Literal[True]
    look_through_equity_pct: float = Field(ge=0, le=100)
    look_through_equity_is_approximate: Literal[True]
    look_through_basis: str
    look_through_deviation_action_threshold_pct_points: Literal[5]
    typical_holding_period_years_min: int = Field(gt=0)
    typical_holding_period_label: str
    purpose: str
    drawdown_expectation: DrawdownExpectation
    sleeve_mix_pct: SleeveMix
    factor_weights_pct: FactorWeights
    fund_count: Literal[9]
    fund_weights: dict[FundId, float] = Field(min_length=9, max_length=9)
    total_weight: Literal[100.0]
    rebalancing: BasketRebalancing
    caps: BasketCaps

    @model_validator(mode="after")
    def validate_totals(self) -> Basket:
        if exact_sum(list(self.fund_weights.values())) != Decimal("100.0"):
            raise ValueError(f"{self.id} fund weights must total exactly 100.0")
        if exact_sum(self.sleeve_mix_pct.values()) != Decimal("100.0"):
            raise ValueError(f"{self.id} sleeve mix must total exactly 100.0")
        if exact_sum(self.factor_weights_pct.values()) != Decimal("100.0"):
            raise ValueError(f"{self.id} factor weights must total exactly 100.0")
        if any(weight <= 0 for weight in self.fund_weights.values()):
            raise ValueError(f"{self.id} fund_weights must contain positive lines only")
        return self


class BasketWeights(StrictModel):
    aggressive: float = Field(ge=0, le=100)
    balanced: float = Field(ge=0, le=100)
    conservative: float = Field(ge=0, le=100)

    def for_basket(self, basket_id: BasketId) -> float:
        return getattr(self, basket_id)


class Holding(StrictModel):
    name: str
    weight_pct: float = Field(ge=0, le=100)


class ExitLoad(StrictModel):
    rate_pct: float = Field(ge=0)
    within_days: int = Field(gt=0)
    text: str


class TaxTreatment(StrictModel):
    code: str
    classification: str
    summary: str
    investor_slab_rate_applies: bool
    holding_period_independent: bool
    all_holding_periods_rate_type: Literal["investor_slab", "not_applicable"]
    short_term_rate_type: Literal["fixed", "investor_slab", "not_applicable"]
    short_term_rate_pct: float | None = Field(default=None, ge=0, le=100)
    short_term_max_months: int | None = Field(default=None, ge=0)
    long_term_rate_type: Literal["fixed", "not_applicable"]
    long_term_rate_pct: float | None = Field(default=None, ge=0, le=100)
    long_term_after_months: int | None = Field(default=None, ge=0)
    annual_ltcg_exemption_inr: int | None = Field(default=None, ge=0)
    indexation: bool | None
    distributions_by_component: bool
    acquisition_date_condition: str | None
    notes: list[str]
    source_pages: list[str] = Field(min_length=1)
    override_applied: bool

    @model_validator(mode="after")
    def validate_rate_fields(self) -> TaxTreatment:
        if self.short_term_rate_type == "fixed" and self.short_term_rate_pct is None:
            raise ValueError("Fixed short-term tax requires a rate")
        if self.long_term_rate_type == "fixed" and self.long_term_rate_pct is None:
            raise ValueError("Fixed long-term tax requires a rate")
        if self.holding_period_independent:
            if self.all_holding_periods_rate_type != "investor_slab":
                raise ValueError("Holding-period-independent V1 treatment must be investor slab")
            if self.short_term_rate_pct is not None or self.long_term_rate_pct is not None:
                raise ValueError("Slab-rate treatment must not hardcode investor-specific rates")
        return self


class RemovalTrigger(StrictModel):
    id: str
    metric: str
    operator: str | None
    threshold: float | None
    unit: str | None
    window_periods: int | None = Field(default=None, gt=0)
    window_unit: WindowUnit | None
    consecutive: bool | None
    qualifier: str | None
    action: str


class OverlapWarning(StrictModel):
    type: str
    shared_holdings: list[str]
    other_fund_ids: list[FundId]
    note: str


class DeskFactorEntry(StrictModel):
    read: str | None
    rationale: str | None


class AdditionalDeskRead(StrictModel):
    factor: str
    read: str
    rationale: str


class DeskFactorRead(StrictModel):
    value: DeskFactorEntry
    growth: DeskFactorEntry
    quality: DeskFactorEntry
    momentum: DeskFactorEntry
    low_volatility: DeskFactorEntry
    additional: list[AdditionalDeskRead]


class Fund(StrictModel):
    id: FundId
    name: str
    amc: str | None
    sleeve: SleeveId
    execution_rail: Literal["bse_star_mf", "demat_exchange"] = "bse_star_mf"
    category: str
    benchmark: str | None
    launch_date: date | None
    aum_crore: float | None = Field(default=None, ge=0)
    expense_ratio_direct_pct: float | None = Field(default=None, ge=0)
    exit_load: ExitLoad | None
    managers: list[str] | None
    top_5_holdings: list[Holding] | None = Field(default=None, max_length=5)
    weights_by_basket: BasketWeights
    tax_treatment: TaxTreatment
    removal_triggers: list[RemovalTrigger] = Field(min_length=1)
    overlap_warnings: list[OverlapWarning]
    desk_factor_read: DeskFactorRead
    is_five_year_gate_exception: bool
    five_year_gate_note: str
    additional_disclosures: dict[str, Any]


class BacktestProxyStub(StrictModel):
    proxy_index: None
    status: Literal["unassigned"]
    notes: str = Field(min_length=1)


class BacktestProxyMap(StrictModel):
    old_bridge_focused: BacktestProxyStub
    abakkus_flexi_cap: BacktestProxyStub
    axis_income_plus_arbitrage_passive_fof: BacktestProxyStub
    edelweiss_nifty_reits_and_realty_index: BacktestProxyStub
    mirae_asset_gold_silver_passive_fof: BacktestProxyStub

    def ids(self) -> set[str]:
        return set(type(self).model_fields)


class AppendixD(StrictModel):
    internal_only: Literal[True]
    as_of: date
    source: str
    current_basket_lineup: dict[BasketId, list[FundId]]
    current_weights_by_fund: dict[FundId, BasketWeights]
    total_weight_by_basket: dict[BasketId, Literal[100.0]]
    public_export: Literal["forbidden"]


class PublicExportPolicy(StrictModel):
    default_deny: Literal[True]
    appendix_d_allowed: Literal[False]
    current_weights_and_lineup_allowed: Literal[False]
    required_export_action: str
    excluded_json_pointers: list[str]


class DataGap(StrictModel):
    id: str
    affected_fund_ids: list[FundId]
    issue: str


class BasketsV1(StrictModel):
    schema_version: Literal["sikka.baskets.v1"]
    methodology_version: Literal["1.0"]
    document_date: date
    weights_as_of: date
    weight_unit: Literal["percent_of_basket"]
    internal_only: Literal[True]
    source_documents: list[SourceDocument] = Field(min_length=2, max_length=2)
    scope: Scope
    construction_rules: ConstructionRules
    baskets: list[Basket] = Field(min_length=3, max_length=3)
    funds: list[Fund] = Field(min_length=13, max_length=13)
    backtest_proxy_map: BacktestProxyMap
    appendix_d: AppendixD
    public_export_policy: PublicExportPolicy
    tax_caveat: str
    data_gaps_and_ambiguities: list[DataGap]

    @model_validator(mode="after")
    def validate_cross_file_invariants(self) -> BasketsV1:
        fund_ids = [fund.id for fund in self.funds]
        if len(set(fund_ids)) != 13:
            raise ValueError("Thirteen unique fund IDs are required")
        funds = {fund.id: fund for fund in self.funds}
        expected_baskets = {"aggressive", "balanced", "conservative"}
        if {basket.id for basket in self.baskets} != expected_baskets:
            raise ValueError("Basket IDs must be aggressive, balanced, conservative")

        for basket in self.baskets:
            appendix_lineup = self.appendix_d.current_basket_lineup.get(basket.id, [])
            if set(appendix_lineup) != set(basket.fund_weights) or len(appendix_lineup) != 9:
                raise ValueError(f"Appendix D lineup mismatch for {basket.id}")
            for fund in self.funds:
                duplicated_weight = fund.weights_by_basket.for_basket(basket.id)
                line_weight = basket.fund_weights.get(fund.id)
                if (duplicated_weight > 0) != (line_weight is not None):
                    raise ValueError(f"Lineup mismatch for {basket.id}/{fund.id}")
                if line_weight is not None:
                    if line_weight != duplicated_weight:
                        raise ValueError(f"Duplicated weight mismatch for {basket.id}/{fund.id}")
                    maximum = 20.0 if fund.sleeve == "ballast" else 15.0
                    if line_weight < 5.0 or line_weight > maximum:
                        raise ValueError(f"Weight band breach for {basket.id}/{fund.id}")
                    if Decimal(str(line_weight)) % Decimal("2.5") != 0:
                        raise ValueError(f"Weight step breach for {basket.id}/{fund.id}")
                appendix_weight = self.appendix_d.current_weights_by_fund[
                    fund.id
                ].for_basket(basket.id)
                if appendix_weight != duplicated_weight:
                    raise ValueError(f"Appendix D weight mismatch for {basket.id}/{fund.id}")

        exception_ids = {fund.id for fund in self.funds if fund.is_five_year_gate_exception}
        if exception_ids != self.backtest_proxy_map.ids():
            raise ValueError("Proxy map must exactly match the five gate exceptions")
        axis = funds["axis_income_plus_arbitrage_passive_fof"].tax_treatment
        if not (
            axis.code == "specified_mutual_fund"
            and axis.holding_period_independent
            and axis.investor_slab_rate_applies
            and axis.all_holding_periods_rate_type == "investor_slab"
            and axis.override_applied
        ):
            raise ValueError("Axis specified-mutual-fund tax override is mandatory")
        return self


class GateOutput(StrictModel):
    count: float | None
    min_count: float | None
    max_count: float | None
    current_count: float | None
    unit: str
    approximate: bool
    status: str


class GateRule(StrictModel):
    summary: str
    criteria: list[str] = Field(min_length=1)
    parameters: dict[str, Any]


class GateUI(StrictModel):
    label: str
    count_display: str
    failure_copy: str


class GateBackend(StrictModel):
    rule_id: str
    evaluation_mode: Literal["deterministic"]
    on_failure: str
    on_missing_data: str
    audit_fields: list[str] = Field(min_length=1)


class Gate(StrictModel):
    gate: int = Field(ge=1, le=7)
    id: str
    question: str
    rule: GateRule
    output: GateOutput
    failure_mode_caught: str
    ui: GateUI
    backend: GateBackend


class FactorMetric(StrictModel):
    id: str
    definition: str
    data_source: str
    direction: str
    distortion_treatment: str


class FactorFamily(StrictModel):
    id: FactorId
    purpose: str
    sector_neutral: bool
    scoring_role: str
    fund_level_aggregation: list[str]
    metrics: list[FactorMetric] = Field(min_length=1)
    hard_guards: list[str]


class AxisTaxOverride(StrictModel):
    fund_id: Literal["axis_income_plus_arbitrage_passive_fof"]
    treatment: Literal["specified_mutual_fund_at_investor_slab_regardless_of_holding_period"]
    authoritative_sources: list[str]
    ignored_source: str


class DataIntegrity(StrictModel):
    unknown_field_policy: str
    no_fabrication: Literal[True]
    no_missing_metric_imputation: Literal[True]
    weights_unit: Literal["percent"]
    basket_total_weight_pct: Literal[100.0]
    separate_25_stock_folio_excluded: Literal[True]
    appendix_d_internal_only: Literal[True]
    axis_tax_override: AxisTaxOverride
    desk_factor_reads: str


class FunnelDisplay(StrictModel):
    counts: list[int] = Field(min_length=6, max_length=6)
    labels: list[str]
    approximate_stages: list[int]
    note: str


class Winsorization(StrictModel):
    lower_percentile: Literal[2.5]
    upper_percentile: Literal[97.5]
    within_peer_group: Literal[True]


class CompositeScoring(StrictModel):
    peer_group_order: list[str]
    orientation: str
    winsorization: Winsorization
    standardisation: str
    sector_neutrality_flags: dict[FactorId, bool]
    low_volatility_rule: str
    missing_data: str
    stability_window_quarters: Literal[8]
    drift_window_quarters: Literal[4]
    holdings_ratio_average_disclosures: Literal[12]
    factor_weights_source: str
    fixed_weights: Literal[True]
    optimizer_may_fit_weights_on_evaluation_history: Literal[False]
    macro_signals_in_selection_score: Literal[False]


class GarpRatio(StrictModel):
    operator: str
    threshold: float
    earnings_condition: str | None = None
    growth_definition: str | None = None


class GarpHardFilters(StrictModel):
    pe_ratio: GarpRatio
    peg_ratio: GarpRatio
    value_quality_growth_guard: str
    sole_reason_to_own: Literal[False]
    limitations: str

    @model_validator(mode="after")
    def validate_thresholds(self) -> GarpHardFilters:
        if self.pe_ratio.operator != "<=" or self.pe_ratio.threshold != 50:
            raise ValueError("V1 GARP P/E filter must be <= 50")
        if self.peg_ratio.operator != "<" or self.peg_ratio.threshold != 2:
            raise ValueError("V1 GARP PEG filter must be < 2")
        return self


class Supersector(StrictModel):
    id: str
    sectors: list[str]
    drivers: str
    behaviour: str


class SupersectorMap(StrictModel):
    supersectors: list[Supersector] = Field(min_length=6, max_length=6)
    classification_rule: str
    multi_mapping_policy: str
    known_ambiguity: str


class BasketCap(BasketCaps):
    basket_id: BasketId


class SectorRules(StrictModel):
    benchmark_deviation_explanation_threshold_pct_points: Literal[3]
    fund_sector_drift_flag_pct_points: Literal[10]
    fund_sector_drift_window_years: Literal[1]
    fund_sector_average_quarters: Literal[4]
    overlap_measure: str
    pair_overlap_breach_action: str


class MethodologyConstruction(StrictModel):
    sleeves: list[SleeveId] = Field(min_length=6, max_length=6)
    minimum_fund_weight_pct: Literal[5.0]
    maximum_fund_weight_pct: Literal[15.0]
    weight_step_pct: Literal[2.5]
    ballast_single_fund_maximum_weight_pct: Literal[20.0]
    minimum_funds_per_basket: Literal[8]
    maximum_funds_per_basket: Literal[9]
    direct_plan_growth_only: Literal[True]
    avoid_duplicate_amc_where_avoidable: Literal[True]
    removal_trigger_required: Literal[True]
    separate_25_stock_folio_included: Literal[False]


class RuleEvent(StrictModel):
    id: str
    metric: str
    operator: str
    threshold: float | None
    unit: str | None
    window_periods: int | None = Field(default=None, gt=0)
    window_unit: WindowUnit | None
    action: str
    automatic_trade: bool
    qualifier: str | None


class MechanismPriority(StrictModel):
    order: int = Field(ge=1, le=3)
    mechanism: Literal["cash_flow", "band", "calendar"]
    rule: str


class ExecutionStep(StrictModel):
    order: int = Field(ge=1)
    id: str
    rule: str


class BasketRebalanceRule(StrictModel):
    basket_id: BasketId
    formal_rebalance: str
    check: str
    cash_flow: str
    equity_band_pct_points: float = Field(gt=0)
    default_sleeve_band_pct_points: float | None = Field(default=None, gt=0)
    sleeve_overrides_pct_points: dict[SleeveId, float]
    special_rule: str


class RebalancingRules(StrictModel):
    mechanism_priority: list[MechanismPriority] = Field(min_length=3, max_length=3)
    band_unit: Literal["absolute_percentage_points_from_target"]
    execution_sequence: list[ExecutionStep] = Field(min_length=5, max_length=5)
    max_rebalances_per_quarter: Literal[1]
    stress_event_exception: Literal[True]
    stress_exception_condition: str
    fund_level_review_triggers: list[RuleEvent]
    basket_rules: list[BasketRebalanceRule] = Field(min_length=3, max_length=3)
    prohibited: list[str]

    @model_validator(mode="after")
    def validate_order(self) -> RebalancingRules:
        ordered = sorted(self.mechanism_priority, key=lambda item: item.order)
        if [item.mechanism for item in ordered] != ["cash_flow", "band", "calendar"]:
            raise ValueError("Rebalance priority must be cash_flow -> band -> calendar")
        if [step.order for step in self.execution_sequence] != [1, 2, 3, 4, 5]:
            raise ValueError("Execution sequence must be ordered 1–5")
        return self


class QuintileMultiplier(StrictModel):
    quintile: int = Field(ge=1, le=5)
    label: str
    min_multiplier: float = Field(gt=0)
    max_multiplier: float = Field(gt=0)
    exact_multiplier: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_range(self) -> QuintileMultiplier:
        if self.min_multiplier > self.max_multiplier:
            raise ValueError("Invalid Smart SIP multiplier range")
        if self.exact_multiplier is not None and self.min_multiplier != self.max_multiplier:
            raise ValueError("Exact multiplier cannot coexist with a range")
        return self


class EmergencyBufferGuardrail(StrictModel):
    cash_below_agreed_emergency_buffer_multiplier: Literal[1.0]
    emergency_buffer_inr: None
    overrides_valuation: Literal[True]


class SmartSip(StrictModel):
    base_instalment_invested_every_month: Literal[True]
    valuation_history_years: Literal[5]
    valuation_reference: str
    allocation_input: str
    quintile_multipliers: list[QuintileMultiplier] = Field(min_length=5, max_length=5)
    range_resolution_rule: None
    range_fallback: str
    applies_to_new_money_only: Literal[True]
    never_sells: Literal[True]
    never_borrows: Literal[True]
    allocation_order: str
    annual_multiplier_cap_inr: None
    annual_cap_rule: str
    emergency_buffer_guardrail: EmergencyBufferGuardrail
    variable_component_can_pause_independently: Literal[True]


class SmartEvents(StrictModel):
    events: list[RuleEvent]
    no_forecasting: Literal[True]
    top_up_requires_available_cash_and_below_target_basket: Literal[True]
    never_triggers_equity_sale_to_cash: Literal[True]
    de_risking_owner: str
    client_action_authority: str


class SmartTopUp(StrictModel):
    allocation_order: str
    amount_rule: str
    annual_top_up_cap_inr: None
    large_deviation_threshold_pct_points: Literal[5]
    large_deviation_operator: Literal[">"]
    large_deviation_tranches: Literal[3]
    large_deviation_tranche_fraction: float = Field(gt=0, lt=1)
    tranche_allocation_rule: str
    deployment_window_days: Literal[90]
    at_once_if_client_prefers: Literal[True]
    small_deviation_action: str
    only_existing_basket_funds: Literal[True]
    skip_fund_under_review: Literal[True]
    skip_sleeve_above_band: Literal[True]
    client_choice_recorded: Literal[True]


class SmartFlowGuardrails(StrictModel):
    no_leverage_derivatives_borrowing_or_margin: Literal[True]
    log_fields: list[str]
    opt_in_required: Literal[True]
    one_page_explanation_required: Literal[True]
    client_can_pause_without_conversation: Literal[True]
    missing_input_default: Literal["do_nothing_and_notify"]
    features_may_change_basket_composition: Literal[False]
    composition_change_owner: str


class TransitionBucket(StrictModel):
    id: Literal["keep_at_target", "keep_but_cap", "run_down", "exit", "outside_model"]
    test: str
    action: str


class Transition(StrictModel):
    inventory_required_before_recommendation: Literal[True]
    inventory_fields: list[str]
    bucket_taxonomy: list[TransitionBucket] = Field(min_length=5, max_length=5)
    legacy_fund_matching_rule: str
    new_money_builds_target_first: Literal[True]
    harvest_losses_first: Literal[True]
    spread_gains_across_financial_years: Literal[True]
    respect_twelve_month_boundary: Literal[True]
    exit_load_waiting_rule: str
    never_break_lock_in: Literal[True]
    usual_execution_window_days: Literal[90]
    execution_window_is_typical_not_hardcoded: Literal[True]
    tax_budget_inr_required_before_first_sale: Literal[True]
    progress_metric: str
    stop_condition: str
    client_disclosure: list[str]

    @model_validator(mode="after")
    def validate_bucket_order(self) -> Transition:
        expected = ["keep_at_target", "keep_but_cap", "run_down", "exit", "outside_model"]
        if [bucket.id for bucket in self.bucket_taxonomy] != expected:
            raise ValueError("Transition bucket taxonomy changed")
        return self


class SetOffRules(StrictModel):
    short_term_losses: str
    long_term_losses: str


class TaxCalendarEntry(StrictModel):
    period: str
    action: str


class TaxLossHarvesting(StrictModel):
    lot_level: Literal[True]
    steps: list[str]
    replacement_may_be_same_fund: Literal[False]
    same_scheme_round_trip_prohibited: Literal[True]
    economic_reason_required_even_without_tax: Literal[True]
    harvest_must_pass_funnel: Literal[True]
    set_off: SetOffRules
    carry_forward_years: Literal[8]
    timely_filing_required: Literal[True]
    client_ca_confirmation_required: Literal[True]
    annual_calendar: list[TaxCalendarEntry]
    individual_tax_liability_computed_by_methodology: Literal[False]


class TestingRules(StrictModel):
    evidence_levels: list[str]
    levels_1_or_2_may_be_presented_as_basket_or_firm_performance: Literal[False]
    level_3_requirements: list[str]
    holdings_lag_days: Literal[40]
    dead_fund_register_required: Literal[True]
    all_costs_required: list[str]
    out_of_sample_period_fixed_in_advance: Literal[True]
    start_end_dates_fixed_before_run: Literal[True]
    specification_count_recorded: Literal[True]
    capacity_analysis_required: Literal[True]
    benchmark_fixed_per_sleeve: Literal[True]
    newey_west_overlapping_horizon_adjustment: Literal[True]
    hypothetical_caveat_same_type_size_as_result: Literal[True]
    required_test_note_fields: list[str]


class FutureReturnsRule(StrictModel):
    allowed: Literal[False]
    includes_assumption_based_illustrations: Literal[True]
    includes_tables_and_charts: Literal[True]
    validation: str


class SelfCalculatedPublicRule(StrictModel):
    allowed: Literal[False]
    recognized_verification_agency_required: Literal[True]
    backtest_may_be_presented_as_rating: Literal[False]


class HistoricalPerformanceRule(StrictModel):
    required_fields: list[str]
    all_fields_must_be_adjacent_to_claim: Literal[True]
    outperformance_requires_comparison_period_and_benchmark_in_same_sentence: Literal[True]
    mandatory_warning: str
    standard_warning_concept: str


class PublicBacktestRule(StrictModel):
    default_visibility: Literal["internal_research"]
    external_compliance_review_required: Literal[True]
    simulation_disclaimer_required: Literal[True]
    mandatory_disclaimer: str
    required_assumptions: list[str]
    hypothetical_caveat_same_type_size_as_result: Literal[True]
    unlabelled_equity_curve_allowed: Literal[False]


class AdvertisementGovernance(StrictModel):
    post_issuance_filing_working_days: Literal[3]
    prior_clearance_generally_required: Literal[False]
    celebrity_endorsement_prior_clearance_required: Literal[True]
    compliance_owner: str


class PublicExportControls(StrictModel):
    appendix_d_public_export_allowed: Literal[False]
    current_weights_and_lineup_public_export_allowed: Literal[False]
    default_export_mode: Literal["deny"]
    required_validator: str


class PublicLanguage(StrictModel):
    future_returns: FutureReturnsRule
    self_calculated_public_ratings_rankings_or_risk_adjusted_metrics: SelfCalculatedPublicRule
    historical_performance: HistoricalPerformanceRule
    backtests: PublicBacktestRule
    allowlist: list[str]
    blocklist: list[str]
    case_insensitive_phrase_screen: list[str]
    advertisement_governance: AdvertisementGovernance
    export_controls: PublicExportControls
    validation_error_codes: dict[str, str]

    @model_validator(mode="after")
    def validate_metadata_contract(self) -> PublicLanguage:
        required = {"source", "as_of_date", "benchmark", "period"}
        if set(self.historical_performance.required_fields) != required:
            raise ValueError("Historical performance requires source, date, benchmark, and period")
        return self


class Governance(StrictModel):
    method_owner: str
    review_frequency: Literal["annual"]
    selection_cycle_review: Literal["quarterly"]
    no_mid_cycle_parameter_change_except_recorded_data_error: Literal[True]
    old_versions_archived: Literal[True]
    deviation_register_required: Literal[True]
    model_max_months_since_validation: Literal[12]
    annual_data_audit_required: Literal[True]


class OpenParameter(StrictModel):
    id: str
    issue: str
    fallback: str
    required_resolution: str


class MethodologyRulesV1(StrictModel):
    schema_version: Literal["sikka.methodology_rules.v1"]
    methodology_version: Literal["1.0"]
    document_date: date
    internal_only: Literal[True]
    source_documents: list[SourceDocument] = Field(min_length=2, max_length=2)
    data_integrity: DataIntegrity
    funnel_display: FunnelDisplay
    gates: list[Gate] = Field(min_length=7, max_length=7)
    factor_families: list[FactorFamily] = Field(min_length=5, max_length=5)
    composite_scoring: CompositeScoring
    garp_hard_filters: GarpHardFilters
    supersector_map: SupersectorMap
    basket_caps: list[BasketCap] = Field(min_length=3, max_length=3)
    sector_rules: SectorRules
    construction: MethodologyConstruction
    rebalancing: RebalancingRules
    smart_sip: SmartSip
    smart_events: SmartEvents
    smart_top_up: SmartTopUp
    smart_flow_guardrails: SmartFlowGuardrails
    transition: Transition
    tax_loss_harvesting: TaxLossHarvesting
    testing_rules: TestingRules
    public_language: PublicLanguage
    governance: Governance
    open_parameters: list[OpenParameter]

    @model_validator(mode="after")
    def validate_v1_constants(self) -> MethodologyRulesV1:
        if [gate.gate for gate in self.gates] != list(range(1, 8)):
            raise ValueError("Seven ordered gates are required")
        if self.funnel_display.counts != [1800, 650, 190, 20, 13, 3]:
            raise ValueError("Funnel display counts changed")
        if {family.id for family in self.factor_families} != {
            "value", "growth", "quality", "momentum", "low_volatility"
        }:
            raise ValueError("Five canonical factor families are required")
        expected_caps = {
            "aggressive": (30, 45, 40),
            "balanced": (25, 40, 40),
            "conservative": (20, 35, 40),
        }
        actual_caps = {
            cap.basket_id: (cap.single_sector_pct, cap.supersector_pct, cap.max_pair_overlap_pct)
            for cap in self.basket_caps
        }
        if actual_caps != expected_caps:
            raise ValueError("Basket sector/supersector/overlap caps changed")
        expected_multipliers = [
            (1.5, 2.0, None),
            (1.0, 1.5, None),
            (1.0, 1.0, 1.0),
            (0.75, 0.75, 0.75),
            (0.5, 0.5, 0.5),
        ]
        actual_multipliers = [
            (item.min_multiplier, item.max_multiplier, item.exact_multiplier)
            for item in sorted(self.smart_sip.quintile_multipliers, key=lambda item: item.quintile)
        ]
        if actual_multipliers != expected_multipliers:
            raise ValueError("Smart SIP quintile multipliers changed")
        event_thresholds = {
            event.threshold
            for event in self.smart_events.events
            if event.metric == "benchmark_drawdown_from_peak_pct"
        }
        if event_thresholds != {5.0, 10.0, 15.0, 20.0}:
            raise ValueError("Smart Events must include 5/10/15/20% drawdowns")
        return self


__all__ = [
    "BasketsV1",
    "MethodologyRulesV1",
    "Basket",
    "Fund",
    "TaxTreatment",
    "RemovalTrigger",
    "Gate",
    "FactorFamily",
]
