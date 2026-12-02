import React, { useMemo, useRef, useState } from 'react';
import {
  LayoutChangeEvent,
  PanResponder,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import Svg, { Circle, Defs, Line, LinearGradient, Path, Stop } from 'react-native-svg';
import {
  IconArrowRight,
  IconEye,
  IconEyeOff,
  MoneyText,
  SegmentedControl,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { PERFORMANCE_SERIES } from '../services/wealthApi';
import { CARD_SHADOW, TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { PerformancePoint } from '../types';
import { formatINR } from '../utils/format';
import { triggerImpactHaptic, triggerSelectionHaptic } from '../utils/haptics';

type HorizonKey = '1M' | '6M' | '1Y' | 'ALL';

const HORIZON_OPTIONS: { label: string; value: HorizonKey }[] = [
  { label: '1M', value: '1M' },
  { label: '6M', value: '6M' },
  { label: '1Y', value: '1Y' },
  { label: 'ALL', value: 'ALL' },
];

const CHART_HEIGHT = 152;
const CHART_PAD_TOP = 16;
const CHART_PAD_BOTTOM = 14;

function buildSmoothPaths(
  points: PerformancePoint[],
  width: number,
  height: number
): {
  linePath: string;
  areaPath: string;
  coords: { x: number; y: number }[];
} {
  if (points.length === 0 || width <= 0) {
    return { linePath: '', areaPath: '', coords: [] };
  }

  const values = points.map((p) => p.valueINR);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const span = Math.max(1, maxVal - minVal);
  const usableHeight = height - CHART_PAD_TOP - CHART_PAD_BOTTOM;

  const coords = points.map((p, idx) => {
    const x = points.length === 1 ? width / 2 : (idx / (points.length - 1)) * width;
    const ratio = (p.valueINR - minVal) / span;
    const y = CHART_PAD_TOP + (1 - ratio) * usableHeight;
    return { x, y };
  });

  if (coords.length === 1) {
    const { x, y } = coords[0];
    return {
      linePath: `M ${x} ${y}`,
      areaPath: `M ${x} ${height} L ${x} ${y} L ${x} ${height} Z`,
      coords,
    };
  }

  let linePath = `M ${coords[0].x.toFixed(2)} ${coords[0].y.toFixed(2)}`;
  for (let i = 0; i < coords.length - 1; i++) {
    const curr = coords[i];
    const next = coords[i + 1];
    const midX = (curr.x + next.x) / 2;
    linePath += ` C ${midX.toFixed(2)} ${curr.y.toFixed(2)}, ${midX.toFixed(2)} ${next.y.toFixed(
      2
    )}, ${next.x.toFixed(2)} ${next.y.toFixed(2)}`;
  }

  const last = coords[coords.length - 1];
  const first = coords[0];
  const areaPath = `${linePath} L ${last.x.toFixed(2)} ${height} L ${first.x.toFixed(2)} ${height} Z`;

  return { linePath, areaPath, coords };
}

export const HomeScreen: React.FC = () => {
  const {
    netWorthINR,
    totalGainINR,
    xirrPct,
    driftPct,
    isDriftActionable,
    activeStrategy,
    isPrivacyMode,
    togglePrivacyMode,
    activity,
    holdings,
    ltcgUsedINR,
    ltcgAnnualLimitINR,
    openAccountSheet,
    openInvestSheet,
    openRebalanceSheet,
    setActiveTab,
    setPortfolioSubTab,
    isRefreshing,
    refreshPortfolio,
  } = useWealth();

  const [horizon, setHorizon] = useState<HorizonKey>('1Y');
  const [chartWidth, setChartWidth] = useState(0);
  const [scrubIndex, setScrubIndex] = useState<number | null>(null);
  const [dismissedDriftCard, setDismissedDriftCard] = useState(false);
  const [dismissedTaxCard, setDismissedTaxCard] = useState(false);

  const series = PERFORMANCE_SERIES[horizon];
  const scrubIndexRef = useRef<number | null>(null);
  const chartWidthRef = useRef(0);

  const { linePath, areaPath, coords } = useMemo(
    () => buildSmoothPaths(series, chartWidth, CHART_HEIGHT),
    [series, chartWidth]
  );

  const updateScrubFromX = (locationX: number) => {
    const w = chartWidthRef.current;
    if (w <= 0 || series.length === 0) return;
    const clampedX = Math.max(0, Math.min(w, locationX));
    const idx = Math.round((clampedX / w) * (series.length - 1));
    if (idx !== scrubIndexRef.current) {
      scrubIndexRef.current = idx;
      setScrubIndex(idx);
      triggerSelectionHaptic();
    }
  };

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onMoveShouldSetPanResponder: () => true,
        onPanResponderTerminationRequest: () => false,
        onPanResponderGrant: (evt) => {
          updateScrubFromX(evt.nativeEvent.locationX);
        },
        onPanResponderMove: (evt) => {
          updateScrubFromX(evt.nativeEvent.locationX);
        },
        onPanResponderRelease: () => {
          scrubIndexRef.current = null;
          setScrubIndex(null);
        },
        onPanResponderTerminate: () => {
          scrubIndexRef.current = null;
          setScrubIndex(null);
        },
      }),
    [series.length]
  );

  const handleChartLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    chartWidthRef.current = w;
    setChartWidth(w);
  };

  const activePoint = scrubIndex !== null ? series[scrubIndex] : null;
  const displayedNetWorth = activePoint ? activePoint.valueINR : netWorthINR;
  const activeCoord = scrubIndex !== null ? coords[scrubIndex] : null;

  const ltcgRemaining = Math.max(0, ltcgAnnualLimitINR - ltcgUsedINR);
  const showDriftCard = isDriftActionable && !dismissedDriftCard;
  const showTaxCard = ltcgRemaining > 0 && !dismissedTaxCard;
  const recentActivity = activity.slice(0, 3);

  const sleeveSummaries = useMemo(() => {
    const order = ['Quality Equity', 'Sovereign Gold', 'Short Debt'] as const;
    const colors: Record<(typeof order)[number], string> = {
      'Quality Equity': TOKENS.colors.darkCard,
      'Sovereign Gold': TOKENS.colors.amber,
      'Short Debt': TOKENS.colors.emerald,
    };
    const subtitles: Record<(typeof order)[number], string> = {
      'Quality Equity': 'Direct NSE · Long-term core',
      'Sovereign Gold': 'Gold ETF & SGB · Inflation hedge',
      'Short Debt': 'Liquid & G-Sec · Stability buffer',
    };
    const totals: Record<(typeof order)[number], number> = {
      'Quality Equity': 0,
      'Sovereign Gold': 0,
      'Short Debt': 0,
    };
    holdings.forEach((h) => {
      totals[h.sleeve] += h.shares * h.currentPrice;
    });
    const grandTotal = Math.max(
      1,
      order.reduce((acc, s) => acc + totals[s], 0)
    );
    return order.map((sleeve) => ({
      sleeve,
      valueINR: totals[sleeve],
      pct: Math.round((totals[sleeve] / grandTotal) * 100),
      color: colors[sleeve],
      subtitle: subtitles[sleeve],
    }));
  }, [holdings]);

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
      refreshControl={
        <RefreshControl
          refreshing={isRefreshing}
          onRefresh={() => {
            triggerImpactHaptic('light');
            refreshPortfolio();
          }}
          tintColor={TOKENS.colors.darkCard}
        />
      }
    >
      {/* Minimal iOS Header */}
      <View style={styles.header}>
        <Text style={styles.wordmark}>SikkaWealth</Text>
        <View style={styles.headerRight}>
          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              togglePrivacyMode();
            }}
            style={({ pressed }) => [
              styles.iconButton,
              pressed && styles.pressedScale,
            ]}
            accessibilityLabel={isPrivacyMode ? 'Show balances' : 'Hide balances'}
            hitSlop={8}
          >
            {isPrivacyMode ? (
              <IconEyeOff size={18} color={TOKENS.colors.textPrimary} />
            ) : (
              <IconEye size={18} color={TOKENS.colors.textPrimary} />
            )}
          </Pressable>

          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              openAccountSheet();
            }}
            style={({ pressed }) => [
              styles.avatarPill,
              pressed && styles.pressedScale,
            ]}
            accessibilityLabel="Open account settings"
            hitSlop={8}
          >
            <Text style={styles.avatarText}>PR</Text>
          </Pressable>
        </View>
      </View>

      {/* Net Worth Hero Block */}
      <View style={styles.heroBlock}>
        <View style={styles.heroLabelRow}>
          <Text style={styles.heroLabel}>
            {activePoint
              ? `Direct Demat Value · ${activePoint.dateLabel}`
              : 'Direct Demat Value · CDSL'}
          </Text>
        </View>

        <View style={styles.heroBalanceRow}>
          <MoneyText amount={displayedNetWorth} style={TYPOGRAPHY.heroBalance} />
        </View>

        <View style={styles.returnStrip}>
          <View style={styles.returnLeft}>
            <MoneyText
              amount={totalGainINR}
              signed
              style={styles.returnAmountText}
            />
            <Text style={styles.returnXirrText}>
              {isPrivacyMode ? ' (••• XIRR)' : ` (+${xirrPct.toFixed(1)}% XIRR)`}
            </Text>
          </View>
          <View style={styles.strategyChip}>
            <Text style={styles.strategyChipText} numberOfLines={1}>
              {activeStrategy}
            </Text>
          </View>
        </View>
      </View>

      {/* Interactive Scrubbable Performance Chart */}
      <View style={styles.chartSection}>
        <View
          style={styles.chartWrap}
          onLayout={handleChartLayout}
          {...panResponder.panHandlers}
        >
          {chartWidth > 0 && (
            <Svg width={chartWidth} height={CHART_HEIGHT}>
              <Defs>
                <LinearGradient id="sikkaEmeraldFill" x1="0" y1="0" x2="0" y2="1">
                  <Stop offset="0%" stopColor={TOKENS.colors.emerald} stopOpacity={0.18} />
                  <Stop offset="100%" stopColor={TOKENS.colors.emerald} stopOpacity={0} />
                </LinearGradient>
              </Defs>

              {areaPath !== '' && <Path d={areaPath} fill="url(#sikkaEmeraldFill)" />}
              {linePath !== '' && (
                <Path
                  d={linePath}
                  stroke={TOKENS.colors.emerald}
                  strokeWidth={2.5}
                  fill="none"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              )}

              {activeCoord && (
                <>
                  <Line
                    x1={activeCoord.x}
                    y1={CHART_PAD_TOP - 6}
                    x2={activeCoord.x}
                    y2={CHART_HEIGHT - 4}
                    stroke={TOKENS.colors.divider}
                    strokeWidth={1.5}
                    strokeDasharray="3,3"
                  />
                  <Circle
                    cx={activeCoord.x}
                    cy={activeCoord.y}
                    r={9}
                    fill={TOKENS.colors.emerald}
                    fillOpacity={0.16}
                  />
                  <Circle
                    cx={activeCoord.x}
                    cy={activeCoord.y}
                    r={4.5}
                    fill={TOKENS.colors.emerald}
                    stroke={TOKENS.colors.card}
                    strokeWidth={2}
                  />
                </>
              )}
            </Svg>
          )}
        </View>

        <View style={styles.horizonWrap}>
          <SegmentedControl
            options={HORIZON_OPTIONS}
            value={horizon}
            onChange={(val) => {
              scrubIndexRef.current = null;
              setScrubIndex(null);
              setHorizon(val);
            }}
            compact
          />
        </View>
      </View>

      {/* Dual Action Row */}
      <View style={styles.actionRow}>
        <Pressable
          onPress={() => {
            triggerImpactHaptic('light');
            openInvestSheet();
          }}
          style={({ pressed }) => [
            styles.primaryActionBtn,
            pressed && styles.pressedScale,
          ]}
        >
          <Text style={styles.primaryActionText}>Invest</Text>
        </Pressable>

        <Pressable
          onPress={() => {
            triggerImpactHaptic('light');
            openRebalanceSheet();
          }}
          style={({ pressed }) => [
            styles.secondaryActionBtn,
            pressed && styles.pressedScale,
          ]}
        >
          <View style={styles.rebalanceBtnInner}>
            {isDriftActionable && <View style={styles.amberDot} />}
            <Text style={styles.secondaryActionText}>Rebalance</Text>
          </View>
        </Pressable>
      </View>

      {/* Wealthfront-style Account / Sleeve Stack */}
      <View style={styles.sleevesSection}>
        <View style={styles.sectionHeader}>
          <Text style={TYPOGRAPHY.sectionTitle}>Direct Demat Sleeves</Text>
          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              setPortfolioSubTab('holdings');
              setActiveTab('portfolio');
            }}
            hitSlop={8}
          >
            <Text style={styles.seeAllText}>All holdings</Text>
          </Pressable>
        </View>
        <SurfaceCard padding={0} style={styles.activityCard}>
          {sleeveSummaries.map((item, idx) => (
            <Pressable
              key={item.sleeve}
              onPress={() => {
                triggerSelectionHaptic();
                setPortfolioSubTab('holdings');
                setActiveTab('portfolio');
              }}
              style={({ pressed }) => [
                styles.sleeveRow,
                idx < sleeveSummaries.length - 1 && styles.activityRowBorder,
                pressed && { backgroundColor: TOKENS.colors.groupedFill },
              ]}
            >
              <View style={[styles.sleeveAccentBar, { backgroundColor: item.color }]} />
              <View style={styles.activityLeft}>
                <Text style={styles.activityTitle}>{item.sleeve}</Text>
                <Text style={styles.activitySubtitle} numberOfLines={1}>
                  {item.subtitle}
                </Text>
              </View>
              <View style={styles.activityRight}>
                <MoneyText amount={item.valueINR} style={styles.activityAmount} />
                <Text style={styles.sleevePct}>{item.pct}% weight</Text>
              </View>
            </Pressable>
          ))}
        </SurfaceCard>
      </View>

      {/* Smart Action Queue (Conditional — Max 2 Cards) */}
      {(showDriftCard || showTaxCard) && (
        <View style={styles.queueSection}>
          {showDriftCard && (
            <SurfaceCard padding={16} style={styles.queueCard}>
              <Pressable
                onPress={() => {
                  triggerSelectionHaptic();
                  openRebalanceSheet();
                }}
                style={({ pressed }) => [
                  styles.queueCardBody,
                  pressed && { opacity: 0.78 },
                ]}
              >
                <View style={styles.queueTextWrap}>
                  <View style={styles.queueTitleRow}>
                    <View style={styles.queueDotAmber} />
                    <Text style={styles.queueTitle}>
                      Portfolio drift at {driftPct.toFixed(1)}%
                    </Text>
                  </View>
                  <Text style={styles.queueSubtitle}>
                    We prepared 6 whole-share trades to keep your Demat aligned
                  </Text>
                </View>

                <View style={styles.queueRight}>
                  <Pressable
                    onPress={(e) => {
                      e.stopPropagation();
                      triggerSelectionHaptic();
                      setDismissedDriftCard(true);
                    }}
                    hitSlop={10}
                    style={styles.dismissBtn}
                    accessibilityLabel="Dismiss drift alert"
                  >
                    <Text style={styles.dismissGlyph}>×</Text>
                  </Pressable>
                  <IconArrowRight size={15} color={TOKENS.colors.textSecondary} />
                </View>
              </Pressable>
            </SurfaceCard>
          )}

          {showTaxCard && (
            <SurfaceCard padding={16} style={styles.queueCard}>
              <Pressable
                onPress={() => {
                  triggerSelectionHaptic();
                  setActiveTab('tax');
                }}
                style={({ pressed }) => [
                  styles.queueCardBody,
                  pressed && { opacity: 0.78 },
                ]}
              >
                <View style={styles.queueTextWrap}>
                  <View style={styles.queueTitleRow}>
                    <View style={styles.queueDotEmerald} />
                    <Text style={styles.queueTitle}>
                      {formatINR(ltcgRemaining)} Sec 112A quota left
                    </Text>
                  </View>
                  <Text style={styles.queueSubtitle}>
                    Tax-free LTCG harvest available before Mar 31
                  </Text>
                </View>

                <View style={styles.queueRight}>
                  <Pressable
                    onPress={(e) => {
                      e.stopPropagation();
                      triggerSelectionHaptic();
                      setDismissedTaxCard(true);
                    }}
                    hitSlop={10}
                    style={styles.dismissBtn}
                    accessibilityLabel="Dismiss tax quota alert"
                  >
                    <Text style={styles.dismissGlyph}>×</Text>
                  </Pressable>
                  <IconArrowRight size={15} color={TOKENS.colors.textSecondary} />
                </View>
              </Pressable>
            </SurfaceCard>
          )}
        </View>
      )}

      {/* Recent Activity Preview */}
      <View style={styles.activitySection}>
        <View style={styles.sectionHeader}>
          <Text style={TYPOGRAPHY.sectionTitle}>Recent Activity</Text>
          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              setPortfolioSubTab('activity');
              setActiveTab('portfolio');
            }}
            hitSlop={8}
            style={({ pressed }) => pressed && { opacity: 0.65 }}
          >
            <Text style={styles.seeAllText}>See all</Text>
          </Pressable>
        </View>

        <SurfaceCard padding={0} style={styles.activityCard}>
          {recentActivity.map((item, idx) => {
            const isLast = idx === recentActivity.length - 1;
            return (
              <View
                key={item.id}
                style={[styles.activityRow, !isLast && styles.activityRowBorder]}
              >
                <View style={styles.activityLeft}>
                  <Text style={styles.activityTitle} numberOfLines={1}>
                    {item.title}
                  </Text>
                  <Text style={styles.activitySubtitle} numberOfLines={1}>
                    {item.subtitle} · {item.dateLabel}
                  </Text>
                </View>
                <View style={styles.activityRight}>
                  {typeof item.amountINR === 'number' && (
                    <MoneyText
                      amount={item.amountINR}
                      style={styles.activityAmount}
                    />
                  )}
                  <Text style={styles.activityStatus}>{item.status}</Text>
                </View>
              </View>
            );
          })}
        </SurfaceCard>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
  },
  content: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 12,
    paddingBottom: 136,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 20,
  },
  wordmark: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 20,
    fontWeight: '600',
    letterSpacing: -0.5,
    color: TOKENS.colors.textPrimary,
  },
  headerRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  iconButton: {
    width: 36,
    height: 36,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.card,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    alignItems: 'center',
    justifyContent: 'center',
    ...CARD_SHADOW,
  },
  avatarPill: {
    width: 36,
    height: 36,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
    letterSpacing: 0.3,
  },
  pressedScale: {
    transform: [{ scale: 0.98 }],
    opacity: 0.88,
  },
  heroBlock: {
    marginBottom: 8,
  },
  heroLabelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  heroLabel: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    lineHeight: 16,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  heroBalanceRow: {
    minHeight: 46,
    justifyContent: 'center',
  },
  returnStrip: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: 8,
    gap: 8,
  },
  returnLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    flexShrink: 1,
  },
  returnAmountText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  returnXirrText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  strategyChip: {
    backgroundColor: TOKENS.colors.pillFill,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: TOKENS.radius.pill,
  },
  strategyChipText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.darkCard,
  },
  chartSection: {
    marginTop: 8,
    marginBottom: 18,
  },
  chartWrap: {
    height: CHART_HEIGHT,
    width: '100%',
  },
  horizonWrap: {
    marginTop: 10,
  },
  actionRow: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 20,
  },
  primaryActionBtn: {
    flex: 1,
    height: 48,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryActionText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 15,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  secondaryActionBtn: {
    flex: 1,
    height: 48,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.pillFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  rebalanceBtnInner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 7,
  },
  amberDot: {
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: TOKENS.colors.amber,
  },
  secondaryActionText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 15,
    fontWeight: '600',
    color: TOKENS.colors.darkCard,
  },
  queueSection: {
    gap: 10,
    marginBottom: 22,
  },
  queueCard: {
    borderRadius: TOKENS.radius.card,
  },
  queueCardBody: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  queueTextWrap: {
    flex: 1,
  },
  queueTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  queueDotAmber: {
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: TOKENS.colors.amber,
  },
  queueDotEmerald: {
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: TOKENS.colors.emerald,
  },
  queueTitle: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  queueSubtitle: {
    marginTop: 3,
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 12,
    lineHeight: 17,
    color: TOKENS.colors.textSecondary,
    paddingLeft: 15,
  },
  queueRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  dismissBtn: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dismissGlyph: {
    fontSize: 16,
    lineHeight: 18,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  activitySection: {
    marginTop: 2,
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  seeAllText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  activityCard: {
    overflow: 'hidden',
  },
  activityRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 14,
    gap: 12,
  },
  activityRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  activityLeft: {
    flex: 1,
  },
  activityTitle: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  activitySubtitle: {
    marginTop: 2,
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  activityRight: {
    alignItems: 'flex-end',
  },
  activityAmount: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  activityStatus: {
    marginTop: 2,
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.emerald,
  },
  sleevesSection: {
    marginBottom: 20,
  },
  sleeveRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 14,
    gap: 12,
  },
  sleeveAccentBar: {
    width: 4,
    height: 30,
    borderRadius: 2,
  },
  sleevePct: {
    marginTop: 2,
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
});
