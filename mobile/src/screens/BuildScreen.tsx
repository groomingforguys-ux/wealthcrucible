import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Animated,
  LayoutAnimation,
  Platform,
  Pressable,
  SafeAreaView,
  StyleSheet,
  Text,
  UIManager,
  View,
} from 'react-native';
import Svg, { Defs, LinearGradient, Path, Stop } from 'react-native-svg';
import {
  CollapsibleNavBar,
  IconArrowRight,
  IconCheck,
  IconClose,
  IconPlus,
  IconShield,
  SegmentedControl,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import {
  buildCustomAiPortfolio,
  buildMutualFundPortfolio,
  CURATED_BASKETS,
  type CustomPortfolioApiResponse,
  type PortfolioBuildResult,
} from '../services/wealthApi';
import { CARD_SHADOW, TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import {
  BasketSpec,
  BuildMode,
  DrawdownOption,
  DriftBandOption,
  HorizonOption,
  TaxSlabOption,
} from '../types';
import { formatINR } from '../utils/format';
import {
  triggerImpactHaptic,
  triggerSelectionHaptic,
  triggerSuccessHaptic,
} from '../utils/haptics';

if (Platform.OS === 'android' && UIManager.setLayoutAnimationEnabledExperimental) {
  UIManager.setLayoutAnimationEnabledExperimental(true);
}

const MIN_CORPUS = 500_000;
const MAX_CORPUS = 20_000_000;

const CORPUS_PRESETS: { label: string; value: number }[] = [
  { label: '₹10L', value: 1_000_000 },
  { label: '₹25L', value: 2_500_000 },
  { label: '₹50L', value: 5_000_000 },
  { label: '₹1 Cr', value: 10_000_000 },
  { label: '₹2 Cr', value: 20_000_000 },
];

const HORIZON_OPTIONS: HorizonOption[] = ['3–5 Yrs', '5–10 Yrs', '10+ Yrs'];
const DRAWDOWN_OPTIONS: DrawdownOption[] = ['Conservative', 'Balanced', 'Growth'];
const DRIFT_OPTIONS: DriftBandOption[] = [2.5, 3.5, 5.0];
const TAX_SLAB_OPTIONS: TaxSlabOption[] = ['20%', '30%', '30% + Surcharge'];
const ESOP_SUGGESTIONS = ['WIPRO', 'RELIANCE', 'HDFCBANK', 'INFY', 'TCS'];

export const BuildScreen: React.FC = () => {
  const {
    buildMode,
    setBuildMode,
    activeStrategy,
    setActiveStrategy,
    mandate,
    updateMandate,
    openRebalanceSheet,
    openInvestSheet,
    openBasketDetailSheet,
    netWorthINR,
  } = useWealth();

  const [expandedBasketId, setExpandedBasketId] = useState<BasketSpec['id'] | null>('CORE');
  const [esopPickerOpen, setEsopPickerOpen] = useState(false);
  const [pathMonthlySip, setPathMonthlySip] = useState(50000);
  const [pathYears, setPathYears] = useState<5 | 10 | 15>(10);
  const [productMode, setProductMode] = useState<'equity' | 'mutual_funds'>('equity');
  const [liveBuild, setLiveBuild] = useState<PortfolioBuildResult | null>(null);
  const [liveEquityBuild, setLiveEquityBuild] = useState<CustomPortfolioApiResponse | null>(null);
  const scrollY = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (buildMode !== 'personalized') return;
    let cancelled = false;
    const riskAppetite =
      mandate.drawdownComfort === 'Conservative'
        ? 'conservative'
        : mandate.drawdownComfort === 'Growth'
          ? 'aggressive'
          : 'moderate';
    const horizonYears =
      mandate.horizon === '3–5 Yrs' ? 4 : mandate.horizon === '5–10 Yrs' ? 7 : 12;

    if (productMode === 'mutual_funds') {
      void buildMutualFundPortfolio({
        goal: 'wealth_creation',
        horizon_years: horizonYears,
        risk_appetite: riskAppetite,
        lump_sum: mandate.corpusINR,
        monthly_sip: pathMonthlySip,
      }).then((res) => {
        if (!cancelled && res) {
          setLiveBuild(res);
        }
      });
    } else {
      void buildCustomAiPortfolio({
        capital: mandate.corpusINR,
        horizonYears,
        drawdownComfort: mandate.drawdownComfort,
        goal: 'TAX_AWARE',
        excludedTickers: mandate.excludedTickers,
      }).then((res) => {
        if (!cancelled && res) {
          setLiveEquityBuild(res);
        }
      });
    }

    return () => {
      cancelled = true;
    };
  }, [buildMode, productMode, mandate.drawdownComfort, mandate.horizon, mandate.corpusINR, mandate.excludedTickers, pathMonthlySip]);

  const riskScore =
    mandate.drawdownComfort === 'Conservative'
      ? 3.0
      : mandate.drawdownComfort === 'Growth'
        ? 9.0
        : 6.5;

  const projectedSeries = useMemo(() => {
    const annualRate =
      mandate.drawdownComfort === 'Conservative'
        ? 0.112
        : mandate.drawdownComfort === 'Growth'
          ? 0.168
          : 0.142;
    const monthlyRate = annualRate / 12;
    const points: { year: number; value: number }[] = [];
    let bal = netWorthINR;
    points.push({ year: 0, value: bal });
    for (let yr = 1; yr <= pathYears; yr++) {
      for (let m = 0; m < 12; m++) {
        bal = bal * (1 + monthlyRate) + pathMonthlySip;
      }
      points.push({ year: yr, value: Math.round(bal) });
    }
    return points;
  }, [netWorthINR, pathMonthlySip, pathYears, mandate.drawdownComfort]);

  const projectedTargetINR = projectedSeries[projectedSeries.length - 1]?.value ?? netWorthINR;

  const pathSvg = useMemo(() => {
    const w = 310;
    const h = 110;
    const vals = projectedSeries.map((p) => p.value);
    const minV = Math.min(...vals);
    const maxV = Math.max(...vals);
    const span = Math.max(1, maxV - minV);
    const pts = projectedSeries.map((p, idx) => ({
      x: (idx / Math.max(1, projectedSeries.length - 1)) * w,
      y: 12 + (1 - (p.value - minV) / span) * (h - 24),
    }));
    let line = `M ${pts[0].x.toFixed(1)} ${pts[0].y.toFixed(1)}`;
    for (let i = 0; i < pts.length - 1; i++) {
      const midX = (pts[i].x + pts[i + 1].x) / 2;
      line += ` C ${midX.toFixed(1)} ${pts[i].y.toFixed(1)}, ${midX.toFixed(1)} ${pts[i + 1].y.toFixed(1)}, ${pts[i + 1].x.toFixed(1)} ${pts[i + 1].y.toFixed(1)}`;
    }
    const area = `${line} L ${w} ${h} L 0 ${h} Z`;
    return { line, area, w, h };
  }, [projectedSeries]);

  const handleToggleBasket = (id: BasketSpec['id']) => {
    triggerSelectionHaptic();
    LayoutAnimation.configureNext(LayoutAnimation.Presets.easeInEaseOut);
    setExpandedBasketId((prev) => (prev === id ? null : id));
  };

  const handleAllocateBasket = (basket: BasketSpec) => {
    triggerSuccessHaptic();
    setActiveStrategy(basket.name);
  };

  const handleStepCorpus = (delta: number) => {
    triggerImpactHaptic('light');
    const next = Math.min(MAX_CORPUS, Math.max(MIN_CORPUS, mandate.corpusINR + delta));
    updateMandate({ corpusINR: next });
  };

  const handleSelectCorpusPreset = (value: number) => {
    triggerSelectionHaptic();
    updateMandate({ corpusINR: value });
  };

  const handleRemoveExcluded = (ticker: string) => {
    triggerSelectionHaptic();
    updateMandate({
      excludedTickers: mandate.excludedTickers.filter((t) => t !== ticker),
    });
  };

  const handleAddExcluded = (ticker: string) => {
    triggerSelectionHaptic();
    if (!mandate.excludedTickers.includes(ticker)) {
      updateMandate({
        excludedTickers: [...mandate.excludedTickers, ticker],
      });
    }
    setEsopPickerOpen(false);
  };

  const handlePreviewCustomRebalance = () => {
    triggerSuccessHaptic();
    setActiveStrategy('Custom 1-of-1');
    openRebalanceSheet();
  };

  const availableEsopOptions = ESOP_SUGGESTIONS.filter(
    (t) => !mandate.excludedTickers.includes(t)
  );

  return (
    <SafeAreaView style={styles.safeArea}>
      <CollapsibleNavBar scrollY={scrollY} title="Build" />
      <Animated.ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        scrollEventThrottle={16}
        onScroll={Animated.event(
          [{ nativeEvent: { contentOffset: { y: scrollY } } }],
          { useNativeDriver: true }
        )}
      >
        <View style={styles.header}>
          <Text style={TYPOGRAPHY.screenTitle}>Build</Text>
          <Text style={styles.headerSubtitle}>
            Choose a curated model basket or tailor a 1-of-1 Demat mandate.
          </Text>
          <View style={styles.segmentedWrap}>
            <SegmentedControl<BuildMode>
              options={[
                { label: 'Baskets', value: 'curated' },
                { label: '1-of-1', value: 'personalized' },
                { label: 'Goal Path', value: 'path' },
              ]}
              value={buildMode}
              onChange={setBuildMode}
            />
          </View>
        </View>

        {buildMode === 'curated' ? (
          <View style={styles.basketList}>
            {CURATED_BASKETS.map((basket) => {
              const isActive = activeStrategy === basket.name;
              const isExpanded = expandedBasketId === basket.id;

              return (
                <SurfaceCard
                  key={basket.id}
                  variant="elevated"
                  padding={18}
                  style={[styles.basketCard, isActive && styles.basketCardActive]}
                >
                  <Pressable
                    onPress={() => handleToggleBasket(basket.id)}
                    style={({ pressed }) => [pressed && styles.pressed]}
                  >
                    <View style={styles.basketTopRow}>
                      <View style={styles.basketTitleWrap}>
                        <Text style={styles.basketName}>{basket.name}</Text>
                        <Text style={styles.basketRiskTag}>{basket.riskTag}</Text>
                      </View>
                      <View style={styles.basketRightBadges}>
                        {isActive && <StatusPill label="Active" tone="emerald" />}
                        <View style={styles.targetPill}>
                          <Text style={styles.targetPillText}>
                            {basket.targetProfilePct.toFixed(1)}% Target Profile
                          </Text>
                        </View>
                      </View>
                    </View>

                    <Text style={styles.basketAllocationSummary}>
                      {basket.allocationSummary}
                    </Text>

                    <View style={styles.allocationBarTrack}>
                      <View
                        style={[
                          styles.allocationSegment,
                          {
                            flex: basket.allocation.equity,
                            backgroundColor: TOKENS.colors.darkCard,
                          },
                        ]}
                      />
                      <View
                        style={[
                          styles.allocationSegment,
                          {
                            flex: basket.allocation.gold,
                            backgroundColor: TOKENS.colors.amber,
                          },
                        ]}
                      />
                      <View
                        style={[
                          styles.allocationSegment,
                          {
                            flex: basket.allocation.debt,
                            backgroundColor: TOKENS.colors.emerald,
                          },
                        ]}
                      />
                    </View>

                    <View style={styles.basketMetaRow}>
                      <View style={styles.guardrailBadge}>
                        <IconShield size={13} color={TOKENS.colors.emerald} />
                        <Text style={styles.guardrailText}>{basket.guardrailSummary}</Text>
                      </View>
                      <Text style={styles.expandHint}>
                        {isExpanded ? 'Hide rules' : 'View rules'}
                      </Text>
                    </View>
                  </Pressable>

                  {isExpanded && (
                    <View style={styles.rulesContainer}>
                      <View style={styles.divider} />
                      <Text style={styles.rulesHeading}>Rebalance Rules</Text>
                      <View style={styles.rulesList}>
                        {basket.rules.map((rule) => (
                          <View key={rule} style={styles.ruleRow}>
                            <View style={styles.ruleCheckCircle}>
                              <IconCheck size={12} color={TOKENS.colors.emerald} strokeWidth={2.2} />
                            </View>
                            <Text style={styles.ruleText}>{rule}</Text>
                          </View>
                        ))}
                      </View>

                      <View style={styles.basketCtaRow}>
                        <Pressable
                          onPress={() => {
                            triggerSelectionHaptic();
                            openBasketDetailSheet(basket.id);
                          }}
                          style={({ pressed }) => [
                            styles.constituentsBtn,
                            pressed && styles.btnPressed,
                          ]}
                        >
                          <Text style={styles.constituentsBtnText}>Constituents</Text>
                        </Pressable>

                        <Pressable
                          onPress={() => handleAllocateBasket(basket)}
                          style={({ pressed }) => [
                            styles.allocateBtn,
                            { flex: 1 },
                            isActive && styles.allocateBtnActive,
                            pressed && styles.btnPressed,
                          ]}
                        >
                          <Text
                            style={[
                              styles.allocateBtnText,
                              isActive && styles.allocateBtnTextActive,
                            ]}
                          >
                            {isActive ? `Allocated` : 'Allocate'}
                          </Text>
                          {!isActive && (
                            <IconArrowRight size={15} color={TOKENS.colors.textInverse} />
                          )}
                        </Pressable>
                      </View>
                    </View>
                  )}
                </SurfaceCard>
              );
            })}
          </View>
        ) : buildMode === 'personalized' ? (
          <View style={styles.mandateContainer}>
            {/* Dual-Product Segmented Toggle: Direct Equity vs Direct Mutual Funds */}
            <SegmentedControl<'equity' | 'mutual_funds'>
              options={[
                { value: 'equity', label: 'Direct Equity' },
                { value: 'mutual_funds', label: 'Direct Mutual Funds' },
              ]}
              value={productMode}
              onChange={setProductMode}
            />

            {/* Wealthfront-style Risk Score Card */}
            <SurfaceCard variant="elevated" padding={18}>
              <View style={styles.cardHeaderRow}>
                <View>
                  <Text style={TYPOGRAPHY.cardTitle}>Risk Score</Text>
                  <Text style={styles.helperText}>
                    Calibrates your Equity, Gold & Debt mix
                  </Text>
                </View>
                <StatusPill
                  label={`${riskScore.toFixed(1)} / 10`}
                  tone={riskScore >= 8 ? 'amber' : riskScore <= 4 ? 'emerald' : 'dark'}
                />
              </View>
              <View style={styles.riskBarTrack}>
                <View
                  style={[
                    styles.riskBarFill,
                    { width: `${(riskScore / 10) * 100}%` },
                  ]}
                />
              </View>
              <View style={styles.riskScaleLabels}>
                {(
                  [
                    { label: '3.0 Defensive', mode: 'Conservative' },
                    { label: '6.5 Balanced', mode: 'Balanced' },
                    { label: '9.0 Growth', mode: 'Growth' },
                  ] as const
                ).map((item) => {
                  const act = mandate.drawdownComfort === item.mode;
                  return (
                    <Pressable
                      key={item.mode}
                      onPress={() => {
                        triggerSelectionHaptic();
                        updateMandate({ drawdownComfort: item.mode });
                      }}
                      hitSlop={6}
                    >
                      <Text
                        style={[
                          styles.caption,
                          act && { color: TOKENS.colors.textPrimary, fontWeight: '700' },
                        ]}
                      >
                        {item.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </SurfaceCard>

            {/* Target Corpus */}
            <SurfaceCard variant="elevated" padding={18}>
              <Text style={styles.fieldLabel}>Target Corpus</Text>
              <View style={styles.corpusStepperRow}>
                <Pressable
                  onPress={() => handleStepCorpus(-500_000)}
                  disabled={mandate.corpusINR <= MIN_CORPUS}
                  style={({ pressed }) => [
                    styles.stepperBtn,
                    mandate.corpusINR <= MIN_CORPUS && styles.stepperBtnDisabled,
                    pressed && styles.btnPressed,
                  ]}
                >
                  <Text style={styles.stepperBtnText}>−</Text>
                </Pressable>

                <View style={styles.corpusValueWrap}>
                  <Text style={styles.corpusValueText}>{formatINR(mandate.corpusINR)}</Text>
                  <Text style={styles.corpusRangeText}>
                    ₹5,00,000 – ₹2,00,00,000
                  </Text>
                </View>

                <Pressable
                  onPress={() => handleStepCorpus(500_000)}
                  disabled={mandate.corpusINR >= MAX_CORPUS}
                  style={({ pressed }) => [
                    styles.stepperBtn,
                    mandate.corpusINR >= MAX_CORPUS && styles.stepperBtnDisabled,
                    pressed && styles.btnPressed,
                  ]}
                >
                  <Text style={styles.stepperBtnText}>+</Text>
                </Pressable>
              </View>

              <View style={styles.chipRow}>
                {CORPUS_PRESETS.map((preset) => {
                  const selected = mandate.corpusINR === preset.value;
                  return (
                    <Pressable
                      key={preset.label}
                      onPress={() => handleSelectCorpusPreset(preset.value)}
                      style={[styles.choiceChip, selected && styles.choiceChipActive]}
                    >
                      <Text
                        style={[
                          styles.choiceChipText,
                          selected && styles.choiceChipTextActive,
                        ]}
                      >
                        {preset.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </SurfaceCard>

            {/* Horizon & Drawdown Comfort */}
            <SurfaceCard variant="elevated" padding={18}>
              <Text style={styles.fieldLabel}>Investment Horizon</Text>
              <View style={styles.chipRow}>
                {HORIZON_OPTIONS.map((opt) => {
                  const selected = mandate.horizon === opt;
                  return (
                    <Pressable
                      key={opt}
                      onPress={() => {
                        triggerSelectionHaptic();
                        updateMandate({ horizon: opt });
                      }}
                      style={[styles.choiceChipFlex, selected && styles.choiceChipActive]}
                    >
                      <Text
                        style={[
                          styles.choiceChipText,
                          selected && styles.choiceChipTextActive,
                        ]}
                      >
                        {opt}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>

              <View style={styles.sectionSpacer} />

              <Text style={styles.fieldLabel}>Drawdown Comfort</Text>
              <View style={styles.chipRow}>
                {DRAWDOWN_OPTIONS.map((opt) => {
                  const selected = mandate.drawdownComfort === opt;
                  return (
                    <Pressable
                      key={opt}
                      onPress={() => {
                        triggerSelectionHaptic();
                        updateMandate({ drawdownComfort: opt });
                      }}
                      style={[styles.choiceChipFlex, selected && styles.choiceChipActive]}
                    >
                      <Text
                        style={[
                          styles.choiceChipText,
                          selected && styles.choiceChipTextActive,
                        ]}
                      >
                        {opt}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </SurfaceCard>

            {/* Drift Band & Tax Slab */}
            <SurfaceCard variant="elevated" padding={18}>
              <Text style={styles.fieldLabel}>Drift Rebalance Band</Text>
              <View style={styles.chipRow}>
                {DRIFT_OPTIONS.map((opt) => {
                  const selected = mandate.driftBandPct === opt;
                  return (
                    <Pressable
                      key={opt}
                      onPress={() => {
                        triggerSelectionHaptic();
                        updateMandate({ driftBandPct: opt });
                      }}
                      style={[styles.choiceChipFlex, selected && styles.choiceChipActive]}
                    >
                      <Text
                        style={[
                          styles.choiceChipText,
                          selected && styles.choiceChipTextActive,
                        ]}
                      >
                        ±{opt.toFixed(1)}%
                      </Text>
                    </Pressable>
                  );
                })}
              </View>

              <View style={styles.sectionSpacer} />

              <Text style={styles.fieldLabel}>Tax Slab</Text>
              <View style={styles.chipRow}>
                {TAX_SLAB_OPTIONS.map((opt) => {
                  const selected = mandate.taxSlab === opt;
                  return (
                    <Pressable
                      key={opt}
                      onPress={() => {
                        triggerSelectionHaptic();
                        updateMandate({ taxSlab: opt });
                      }}
                      style={[
                        styles.choiceChip,
                        opt === '30% + Surcharge' ? styles.choiceChipWide : styles.choiceChipCompact,
                        selected && styles.choiceChipActive,
                      ]}
                    >
                      <Text
                        style={[
                          styles.choiceChipText,
                          selected && styles.choiceChipTextActive,
                        ]}
                        numberOfLines={1}
                      >
                        {opt}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </SurfaceCard>

            {/* Employer ESOP Lockouts */}
            <SurfaceCard variant="elevated" padding={18}>
              <Text style={styles.fieldLabel}>Employer ESOP Lockouts</Text>
              <View style={styles.esopPillWrap}>
                {mandate.excludedTickers.map((ticker) => (
                  <Pressable
                    key={ticker}
                    onPress={() => handleRemoveExcluded(ticker)}
                    style={styles.esopPill}
                  >
                    <Text style={styles.esopPillText}>{ticker}</Text>
                    <IconClose size={12} color={TOKENS.colors.textSecondary} strokeWidth={2} />
                  </Pressable>
                ))}

                {availableEsopOptions.length > 0 && (
                  <Pressable
                    onPress={() => {
                      triggerSelectionHaptic();
                      setEsopPickerOpen((prev) => !prev);
                    }}
                    style={styles.addEsopBtn}
                  >
                    <IconPlus size={12} color={TOKENS.colors.textPrimary} strokeWidth={2} />
                    <Text style={styles.addEsopText}>Add company</Text>
                  </Pressable>
                )}
              </View>

              {esopPickerOpen && availableEsopOptions.length > 0 && (
                <View style={styles.esopPickerRow}>
                  {availableEsopOptions.map((ticker) => (
                    <Pressable
                      key={ticker}
                      onPress={() => handleAddExcluded(ticker)}
                      style={styles.esopSuggestionChip}
                    >
                      <IconPlus size={11} color={TOKENS.colors.emerald} strokeWidth={2.2} />
                      <Text style={styles.esopSuggestionText}>{ticker}</Text>
                    </Pressable>
                  ))}
                </View>
              )}

              <Text style={styles.helperCopy}>
                Locked out of buys to avoid concentration risk.
              </Text>
            </SurfaceCard>

            {/* Live Output Summary Card */}
            <SurfaceCard variant="dark" padding={20}>
              <View style={styles.darkHeaderRow}>
                <View>
                  <Text style={styles.darkEyebrow}>
                    {productMode === 'mutual_funds'
                      ? 'DIRECT MUTUAL FUNDS · 9 SLEEVES'
                      : '1-OF-1 DIRECT EQUITY BLUEPRINT'}
                  </Text>
                  <Text style={styles.darkTitle}>
                    {productMode === 'mutual_funds'
                      ? `${liveBuild?.base_basket || 'BALANCED'} Glide-Path Allocation`
                      : 'Custom Demat Allocation'}
                  </Text>
                </View>
                <View style={styles.darkBadge}>
                  <Text style={styles.darkBadgeText}>
                    ±{(productMode === 'equity' && liveEquityBuild
                      ? liveEquityBuild.policy.drift_corridor_pct
                      : mandate.estimatedDriftBandPct
                    ).toFixed(1)}% Drift
                  </Text>
                </View>
              </View>

              <View style={styles.darkMetricsRow}>
                <View style={styles.darkMetricBox}>
                  <Text style={styles.darkMetricValue}>
                    {productMode === 'mutual_funds' && liveBuild
                      ? Math.round(liveBuild.equity_pct)
                      : productMode === 'equity' && liveEquityBuild
                        ? Math.round(liveEquityBuild.allocation.equity_pct)
                        : mandate.equityPct}%
                  </Text>
                  <Text style={styles.darkMetricLabel}>Equity</Text>
                </View>
                <View style={styles.darkMetricDivider} />
                <View style={styles.darkMetricBox}>
                  <Text style={styles.darkMetricValue}>
                    {productMode === 'mutual_funds' && liveBuild
                      ? Math.round(liveBuild.gold_pct)
                      : productMode === 'equity' && liveEquityBuild
                        ? Math.round(liveEquityBuild.allocation.gold_pct)
                        : mandate.goldPct}%
                  </Text>
                  <Text style={styles.darkMetricLabel}>Gold</Text>
                </View>
                <View style={styles.darkMetricDivider} />
                <View style={styles.darkMetricBox}>
                  <Text style={styles.darkMetricValue}>
                    {productMode === 'mutual_funds' && liveBuild
                      ? Math.round(liveBuild.debt_pct)
                      : productMode === 'equity' && liveEquityBuild
                        ? Math.round(liveEquityBuild.allocation.debt_pct)
                        : mandate.debtPct}%
                  </Text>
                  <Text style={styles.darkMetricLabel}>Debt</Text>
                </View>
                <View style={styles.darkMetricDivider} />
                <View style={styles.darkMetricBox}>
                  <Text style={styles.darkMetricValue}>
                    {productMode === 'mutual_funds' && liveBuild
                      ? liveBuild.sleeves.length
                      : productMode === 'equity' && liveEquityBuild
                        ? Object.keys(liveEquityBuild.target_weights || {}).length
                        : mandate.stockCount}
                  </Text>
                  <Text style={styles.darkMetricLabel}>
                    {productMode === 'mutual_funds' ? 'Sleeves' : 'Stocks'}
                  </Text>
                </View>
              </View>

              {productMode === 'mutual_funds' && liveBuild?.sleeves?.length ? (
                <View style={{ marginTop: 12, gap: 6 }}>
                  {liveBuild.sleeves.slice(0, 9).map((s) => (
                    <View
                      key={s.sleeve}
                      style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}
                    >
                      <Text style={{ color: '#D4E2CC', fontSize: 12, flex: 1 }} numberOfLines={1}>
                        {s.sleeve} ({s.target_weight_pct.toFixed(1)}%)
                      </Text>
                      <Text style={{ color: '#B8E970', fontSize: 12, fontWeight: '600', ...TABULAR_NUMS }}>
                        {formatINR(s.lump_sum_inr, { compact: true })} + {formatINR(s.monthly_sip_inr, { compact: true })}/mo
                      </Text>
                    </View>
                  ))}
                </View>
              ) : null}

              <Text style={styles.darkFootnote}>
                {productMode === 'mutual_funds' && liveBuild
                  ? `${liveBuild.base_basket} base (${liveBuild.horizon_adjustment}) · ${liveBuild.disclaimer}`
                  : productMode === 'equity' && liveEquityBuild
                    ? `${liveEquityBuild.policy.optimizer} · ${liveEquityBuild.policy.rationale}`
                    : `Whole-share allocation calibrated for ${formatINR(mandate.corpusINR)} at ${mandate.taxSlab} tax slab.`}
              </Text>

              <Pressable
                onPress={handlePreviewCustomRebalance}
                style={({ pressed }) => [styles.darkCta, pressed && styles.btnPressed]}
              >
                <Text style={styles.darkCtaText}>Preview Custom Rebalance</Text>
                <IconArrowRight size={16} color={TOKENS.colors.textPrimary} strokeWidth={2} />
              </Pressable>
            </SurfaceCard>
          </View>
        ) : (
          <View style={styles.personalizedWrap}>
            {/* Wealthfront Path: Net Worth Today vs Projected */}
            <SurfaceCard style={styles.controlCard}>
              <View style={styles.pathHeroRow}>
                <View style={styles.pathHeroCol}>
                  <Text style={styles.caption}>Net worth today</Text>
                  <Text style={styles.pathHeroValue}>
                    {formatINR(netWorthINR, { compact: true })}
                  </Text>
                </View>
                <View style={styles.pathHeroColRight}>
                  <Text style={styles.caption}>Projected ({pathYears} Yrs)</Text>
                  <Text style={[styles.pathHeroValue, { color: TOKENS.colors.emerald }]}>
                    {formatINR(projectedTargetINR, { compact: true })}
                  </Text>
                </View>
              </View>

              <View style={styles.pathChartWrap}>
                <Svg width="100%" height={pathSvg.h} viewBox={`0 0 ${pathSvg.w} ${pathSvg.h}`}>
                  <Defs>
                    <LinearGradient id="pathFill" x1="0" y1="0" x2="0" y2="1">
                      <Stop offset="0%" stopColor={TOKENS.colors.emerald} stopOpacity={0.2} />
                      <Stop offset="100%" stopColor={TOKENS.colors.emerald} stopOpacity={0} />
                    </LinearGradient>
                  </Defs>
                  <Path d={pathSvg.area} fill="url(#pathFill)" />
                  <Path
                    d={pathSvg.line}
                    stroke={TOKENS.colors.emerald}
                    strokeWidth={2.5}
                    fill="none"
                    strokeLinecap="round"
                  />
                </Svg>
              </View>

              <View style={styles.pathControlsRow}>
                <View style={styles.pathControlBlock}>
                  <Text style={styles.caption}>Monthly SIP</Text>
                  <View style={styles.stepperRowCompact}>
                    <Pressable
                      onPress={() => {
                        triggerSelectionHaptic();
                        setPathMonthlySip((v) => Math.max(10000, v - 10000));
                      }}
                      style={styles.stepperBtnSmall}
                    >
                      <Text style={styles.stepperGlyph}>−</Text>
                    </Pressable>
                    <Text style={styles.pathControlVal}>
                      {formatINR(pathMonthlySip, { compact: true })}
                    </Text>
                    <Pressable
                      onPress={() => {
                        triggerSelectionHaptic();
                        setPathMonthlySip((v) => Math.min(300000, v + 10000));
                      }}
                      style={styles.stepperBtnSmall}
                    >
                      <Text style={styles.stepperGlyph}>+</Text>
                    </Pressable>
                  </View>
                </View>

                <View style={styles.pathControlBlock}>
                  <Text style={styles.caption}>Target Horizon</Text>
                  <View style={styles.chipRow}>
                    {([5, 10, 15] as const).map((yr) => {
                      const active = pathYears === yr;
                      return (
                        <Pressable
                          key={yr}
                          onPress={() => {
                            triggerSelectionHaptic();
                            setPathYears(yr);
                          }}
                          style={[styles.horizonChip, active && styles.optionChipActive]}
                        >
                          <Text
                            style={[
                              styles.optionChipText,
                              active && styles.optionChipTextActive,
                            ]}
                          >
                            {yr}Y
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              </View>
            </SurfaceCard>

            {/* Goal Readiness Cards (Wealthfront COMFORTABLE / MANAGEABLE / STRETCH) */}
            <SurfaceCard padding={0} style={styles.goalsCard}>
              {[
                {
                  title: 'Financial Independence',
                  target: '₹1.25 Cr target',
                  status:
                    projectedTargetINR >= 12500000
                      ? { label: 'COMFORTABLE', tone: 'emerald' as const }
                      : projectedTargetINR >= 9000000
                        ? { label: 'MANAGEABLE', tone: 'amber' as const }
                        : { label: 'STRETCH', tone: 'red' as const },
                },
                {
                  title: 'Home Down Payment',
                  target: '₹45L in 5 Yrs',
                  status:
                    projectedSeries[Math.min(5, projectedSeries.length - 1)]?.value >= 4500000
                      ? { label: 'COMFORTABLE', tone: 'emerald' as const }
                      : { label: 'MANAGEABLE', tone: 'amber' as const },
                },
                {
                  title: 'Sabbatical & Travel Reserve',
                  target: '₹12L liquid buffer',
                  status: { label: 'COMFORTABLE', tone: 'emerald' as const },
                },
              ].map((goal, idx, arr) => (
                <View
                  key={goal.title}
                  style={[
                    styles.goalRow,
                    idx < arr.length - 1 && styles.goalRowBorder,
                  ]}
                >
                  <View style={styles.goalLeft}>
                    <Text style={styles.goalTitle}>{goal.title}</Text>
                    <Text style={styles.goalTarget}>{goal.target}</Text>
                  </View>
                  <StatusPill label={goal.status.label} tone={goal.status.tone} />
                </View>
              ))}
            </SurfaceCard>

            {/* Wealthfront Smart Advice Card */}
            <SurfaceCard variant="dark" padding={18}>
              <Text style={styles.smartAdviceEyebrow}>Where to save</Text>
              <Text style={styles.smartAdviceBody}>
                Routing {formatINR(pathMonthlySip)}/mo into underweight sleeves keeps your
                portfolio drift below ±{mandate.driftBandPct}% with zero capital gains tax.
              </Text>
              <Pressable
                onPress={() => {
                  triggerSelectionHaptic();
                  openInvestSheet();
                }}
                style={({ pressed }) => [styles.darkCta, pressed && styles.btnPressed]}
              >
                <Text style={styles.darkCtaText}>Schedule Monthly SIP</Text>
                <IconArrowRight size={16} color={TOKENS.colors.textPrimary} strokeWidth={2} />
              </Pressable>
            </SurfaceCard>
          </View>
        )}
      </Animated.ScrollView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
  },
  scroll: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: TOKENS.spacing.lg,
    paddingBottom: 32,
  },
  header: {
    marginBottom: TOKENS.spacing.lg,
  },
  headerSubtitle: {
    ...TYPOGRAPHY.body,
    color: TOKENS.colors.textSecondary,
    marginTop: 4,
  },
  segmentedWrap: {
    marginTop: TOKENS.spacing.lg,
  },
  basketList: {
    gap: 14,
  },
  basketCard: {
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
  },
  basketCardActive: {
    borderColor: 'rgba(13, 148, 104, 0.35)',
  },
  pressed: {
    opacity: 0.92,
  },
  btnPressed: {
    transform: [{ scale: 0.98 }],
    opacity: 0.9,
  },
  basketTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: 8,
  },
  basketTitleWrap: {
    flex: 1,
  },
  basketName: {
    ...TYPOGRAPHY.sectionTitle,
    fontSize: 18,
  },
  basketRiskTag: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textSecondary,
    marginTop: 2,
  },
  basketRightBadges: {
    alignItems: 'flex-end',
    gap: 6,
  },
  targetPill: {
    backgroundColor: TOKENS.colors.groupedFill,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: TOKENS.radius.pill,
  },
  targetPillText: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  basketAllocationSummary: {
    ...TYPOGRAPHY.body,
    fontSize: 13,
    color: TOKENS.colors.textPrimary,
    marginTop: 12,
    ...TABULAR_NUMS,
  },
  allocationBarTrack: {
    flexDirection: 'row',
    height: 6,
    borderRadius: TOKENS.radius.pill,
    overflow: 'hidden',
    gap: 2,
    marginTop: 10,
  },
  allocationSegment: {
    height: '100%',
    borderRadius: 2,
  },
  basketMetaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 12,
  },
  guardrailBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  guardrailText: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  expandHint: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textTertiary,
  },
  rulesContainer: {
    marginTop: 14,
  },
  divider: {
    height: 1,
    backgroundColor: TOKENS.colors.divider,
    marginBottom: 12,
  },
  rulesHeading: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textTertiary,
    textTransform: 'uppercase',
    letterSpacing: 0.6,
    marginBottom: 8,
  },
  rulesList: {
    gap: 8,
    marginBottom: 14,
  },
  ruleRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
  },
  ruleCheckCircle: {
    width: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: TOKENS.colors.emeraldSoft,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 1,
  },
  ruleText: {
    ...TYPOGRAPHY.body,
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textSecondary,
    flex: 1,
  },
  allocateBtn: {
    backgroundColor: TOKENS.colors.darkCard,
    borderRadius: TOKENS.radius.md,
    paddingVertical: 13,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  allocateBtnActive: {
    backgroundColor: TOKENS.colors.emeraldSoft,
  },
  allocateBtnText: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  allocateBtnTextActive: {
    color: TOKENS.colors.emerald,
  },

  // Mode B — Personalized Mandate
  mandateContainer: {
    gap: 14,
  },
  fieldLabel: {
    ...TYPOGRAPHY.cardTitle,
    marginBottom: 10,
  },
  sectionSpacer: {
    height: 16,
  },
  corpusStepperRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.lg,
    padding: 8,
    marginBottom: 12,
  },
  stepperBtn: {
    width: 40,
    height: 40,
    borderRadius: TOKENS.radius.md,
    backgroundColor: TOKENS.colors.card,
    alignItems: 'center',
    justifyContent: 'center',
    ...CARD_SHADOW,
  },
  stepperBtnDisabled: {
    opacity: 0.4,
  },
  stepperBtnText: {
    fontSize: 20,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    lineHeight: 22,
  },
  corpusValueWrap: {
    alignItems: 'center',
  },
  corpusValueText: {
    fontSize: 22,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    letterSpacing: -0.5,
    ...TABULAR_NUMS,
  },
  corpusRangeText: {
    ...TYPOGRAPHY.caption,
    marginTop: 2,
    ...TABULAR_NUMS,
  },
  chipRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  choiceChip: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  choiceChipFlex: {
    flex: 1,
    paddingVertical: 9,
    paddingHorizontal: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  choiceChipCompact: {
    paddingHorizontal: 14,
  },
  choiceChipWide: {
    flex: 1,
    minWidth: 130,
  },
  choiceChipActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  choiceChipText: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  choiceChipTextActive: {
    color: TOKENS.colors.textInverse,
    fontWeight: '600',
  },
  esopPillWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  esopPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: TOKENS.colors.groupedFill,
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: TOKENS.radius.pill,
  },
  esopPillText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  addEsopBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    borderWidth: 1,
    borderColor: TOKENS.colors.glassBorder,
    borderStyle: 'dashed',
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: TOKENS.radius.pill,
  },
  addEsopText: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textPrimary,
  },
  esopPickerRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginTop: 10,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
  esopSuggestionChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: TOKENS.colors.emeraldSoft,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: TOKENS.radius.pill,
  },
  esopSuggestionText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  helperCopy: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textTertiary,
    marginTop: 10,
  },

  // Dark Summary Card
  darkHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: 10,
  },
  darkEyebrow: {
    fontSize: 10,
    fontWeight: '600',
    letterSpacing: 0.9,
    color: TOKENS.colors.chartreuse,
  },
  darkTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
    marginTop: 3,
    letterSpacing: -0.3,
  },
  darkBadge: {
    backgroundColor: 'rgba(184, 233, 112, 0.14)',
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: TOKENS.radius.pill,
  },
  darkBadgeText: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.chartreuse,
    ...TABULAR_NUMS,
  },
  darkMetricsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: 'rgba(255, 255, 255, 0.06)',
    borderRadius: TOKENS.radius.md,
    paddingVertical: 14,
    paddingHorizontal: 10,
    marginTop: 16,
  },
  darkMetricBox: {
    flex: 1,
    alignItems: 'center',
  },
  darkMetricValue: {
    fontSize: 20,
    fontWeight: '700',
    color: TOKENS.colors.textInverse,
    ...TABULAR_NUMS,
  },
  darkMetricLabel: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textInverseMuted,
    marginTop: 3,
  },
  darkMetricDivider: {
    width: 1,
    height: 26,
    backgroundColor: 'rgba(255, 255, 255, 0.12)',
  },
  darkFootnote: {
    fontSize: 12,
    lineHeight: 17,
    color: TOKENS.colors.textInverseMuted,
    marginTop: 14,
    ...TABULAR_NUMS,
  },
  darkCta: {
    marginTop: 16,
    backgroundColor: TOKENS.colors.chartreuse,
    borderRadius: TOKENS.radius.md,
    paddingVertical: 14,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  darkCtaText: {
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  personalizedWrap: {
    gap: 14,
  },
  controlCard: {
    gap: 12,
  },
  cardHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  helperText: {
    marginTop: 2,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  caption: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  riskBarTrack: {
    height: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
    overflow: 'hidden',
    marginTop: 4,
  },
  riskBarFill: {
    height: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
  },
  riskScaleLabels: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  pathHeroRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  pathHeroCol: {
    gap: 4,
  },
  pathHeroColRight: {
    alignItems: 'flex-end',
    gap: 4,
  },
  pathHeroValue: {
    fontSize: 24,
    fontWeight: '700',
    letterSpacing: -0.6,
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  pathChartWrap: {
    marginVertical: 4,
  },
  pathControlsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
    gap: 12,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
  pathControlBlock: {
    gap: 6,
  },
  stepperRowCompact: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  stepperBtnSmall: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepperGlyph: {
    fontSize: 16,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  pathControlVal: {
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    minWidth: 56,
    textAlign: 'center',
    ...TABULAR_NUMS,
  },
  horizonChip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  optionChipActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  optionChipText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  optionChipTextActive: {
    color: TOKENS.colors.textInverse,
  },
  goalsCard: {
    overflow: 'hidden',
  },
  goalRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 14,
    gap: 12,
  },
  goalRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  goalLeft: {
    flex: 1,
    gap: 2,
  },
  goalTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  goalTarget: {
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  smartAdviceEyebrow: {
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.9,
    color: TOKENS.colors.chartreuse,
  },
  smartAdviceBody: {
    marginTop: 6,
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textInverse,
    ...TABULAR_NUMS,
  },
  basketCtaRow: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 14,
  },
  constituentsBtn: {
    paddingHorizontal: 16,
    paddingVertical: 13,
    borderRadius: TOKENS.radius.md,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  constituentsBtnText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
});
