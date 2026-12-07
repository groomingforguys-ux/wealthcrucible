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
  IconChevronRight,
  IconEye,
  IconEyeOff,
  MoneyText,
  PressScale,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { PERFORMANCE_SERIES } from '../services/wealthApi';
import { TABULAR_NUMS, TOKENS } from '../theme/tokens';
import { PerformancePoint } from '../types';
import { formatINR } from '../utils/format';
import { triggerImpactHaptic, triggerSelectionHaptic } from '../utils/haptics';

type HorizonKey = '1M' | '6M' | '1Y' | 'ALL';

const HORIZONS: HorizonKey[] = ['1M', '6M', '1Y', 'ALL'];

const CHART_HEIGHT = 164;
const CHART_PAD_TOP = 18;
const CHART_PAD_BOTTOM = 14;

function buildChartGeometry(
  points: PerformancePoint[],
  width: number,
  height: number
): {
  linePath: string;
  areaPath: string;
  baselineY: number;
  coords: { x: number; y: number }[];
} {
  if (points.length === 0 || width <= 0) {
    return { linePath: '', areaPath: '', baselineY: height * 0.7, coords: [] };
  }

  const values = points.map((p) => p.valueINR);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const span = Math.max(1, maxVal - minVal);
  const usableHeight = height - CHART_PAD_TOP - CHART_PAD_BOTTOM;

  const coords = points.map((p, idx) => {
    const x = points.length === 1 ? width / 2 : (idx / (points.length - 1)) * width;
    const norm = (p.valueINR - minVal) / span;
    const y = CHART_PAD_TOP + (1 - norm) * usableHeight;
    return { x, y };
  });

  let linePath = `M ${coords[0].x.toFixed(1)} ${coords[0].y.toFixed(1)}`;
  for (let i = 0; i < coords.length - 1; i++) {
    const curr = coords[i];
    const next = coords[i + 1];
    const midX = (curr.x + next.x) / 2;
    linePath += ` C ${midX.toFixed(1)} ${curr.y.toFixed(1)}, ${midX.toFixed(1)} ${next.y.toFixed(1)}, ${next.x.toFixed(1)} ${next.y.toFixed(1)}`;
  }

  const last = coords[coords.length - 1];
  const first = coords[0];
  const areaPath = `${linePath} L ${last.x.toFixed(1)} ${height} L ${first.x.toFixed(1)} ${height} Z`;
  const baselineY = coords[0].y;

  return { linePath, areaPath, baselineY, coords };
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
    openOnboarding,
    openRiskProfile,
    openCalculators,
    openProfile,
    openFundsSip,
    openImportCas,
    openInvestorEducation,
    kycState,
    sipPlans,
    outsideAssets,
    lastSyncedLabel,
    setActiveTab,
    setPortfolioSubTab,
    dayGainINR,
    dayGainPct,
    isRefreshing,
    refreshPortfolio,
  } = useWealth();

  const [horizon, setHorizon] = useState<HorizonKey>('1Y');
  const [showNifty, setShowNifty] = useState<boolean>(true);
  const [afterTaxNet, setAfterTaxNet] = useState<boolean>(false);
  const [chartWidth, setChartWidth] = useState(0);
  const [scrubIndex, setScrubIndex] = useState<number | null>(null);

  const series = PERFORMANCE_SERIES[horizon];
  const scrubIndexRef = useRef<number | null>(null);
  const chartWidthRef = useRef(0);

  const { linePath, areaPath, baselineY, coords } = useMemo(
    () => buildChartGeometry(series, chartWidth, CHART_HEIGHT),
    [series, chartWidth]
  );

  const niftyLinePath = useMemo(() => {
    if (!showNifty || series.length === 0 || chartWidth <= 0) return '';
    const values = series.map((p) => p.valueINR);
    const minVal = Math.min(...values);
    const maxVal = Math.max(...values);
    const span = Math.max(1, maxVal - minVal);
    const usableHeight = CHART_HEIGHT - CHART_PAD_TOP - CHART_PAD_BOTTOM;
    const pts = series.map((p, idx) => {
      const x = series.length === 1 ? chartWidth / 2 : (idx / (series.length - 1)) * chartWidth;
      const norm = (p.niftyValueINR - minVal) / span;
      const y = CHART_PAD_TOP + (1 - norm) * usableHeight;
      return `${x.toFixed(1)} ${y.toFixed(1)}`;
    });
    return `M ${pts.join(' L ')}`;
  }, [showNifty, series, chartWidth]);

  const kycComplete =
    kycState.panCompleted &&
    kycState.ekycCompleted &&
    kycState.bankCompleted &&
    kycState.nomineeCompleted;
  const failedSipCount = sipPlans.filter((s) => s.status === 'Failed').length;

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
  const recentActivity = activity.slice(0, 3);
  const seriesValues = useMemo(() => series.map((p) => p.valueINR), [series]);
  const seriesMin = seriesValues.length > 0 ? Math.min(...seriesValues) : netWorthINR;
  const seriesMax = seriesValues.length > 0 ? Math.max(...seriesValues) : netWorthINR;

  const sleeveSummaries = useMemo(() => {
    const order = ['Quality Equity', 'Sovereign Gold', 'Short Debt'] as const;
    const colors: Record<(typeof order)[number], string> = {
      'Quality Equity': TOKENS.colors.darkCard,
      'Sovereign Gold': TOKENS.colors.gold,
      'Short Debt': TOKENS.colors.emerald,
    };
    const subtitles: Record<(typeof order)[number], string> = {
      'Quality Equity': '9 Indian blue-chip stocks',
      'Sovereign Gold': '2 gold reserves',
      'Short Debt': '3 safe short-term bonds',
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
          tintColor={TOKENS.colors.textPrimary}
        />
      }
    >
      {/* Top Bar */}
      <View style={styles.header}>
        <View>
          <Text style={styles.wordmark}>SikkaWealth</Text>
          <View style={styles.custodyRow}>
            <Text style={styles.custodyCaption}>Held in your own Demat</Text>
            <Text style={styles.offlineTag}>{lastSyncedLabel}</Text>
          </View>
        </View>
        <View style={styles.headerRight}>
          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              togglePrivacyMode();
            }}
            style={({ pressed }) => [styles.iconBtn, pressed && { opacity: 0.6 }]}
            accessibilityRole="button"
            accessibilityLabel={isPrivacyMode ? 'Show balances' : 'Hide balances'}
            hitSlop={6}
          >
            {isPrivacyMode ? (
              <IconEyeOff size={18} color={TOKENS.colors.textSecondary} />
            ) : (
              <IconEye size={18} color={TOKENS.colors.textSecondary} />
            )}
          </Pressable>

          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              openProfile();
            }}
            style={({ pressed }) => [styles.avatarBtn, pressed && { opacity: 0.8 }]}
            accessibilityRole="button"
            accessibilityLabel="Open profile and compliance"
            hitSlop={6}
          >
            <Text style={styles.avatarText}>PR</Text>
          </Pressable>
        </View>
      </View>

      {/* Needs Your Action — Single Clean Hairline Row */}
      {(!kycComplete || failedSipCount > 0 || isDriftActionable) && (
        <View style={styles.actionStripWrap}>
          {!kycComplete && (
            <Pressable
              onPress={openOnboarding}
              accessibilityRole="button"
              accessibilityLabel="Complete KYC setup"
              style={({ pressed }) => [styles.actionBannerRow, pressed && styles.rowPressed]}
            >
              <View style={styles.actionAccentBar} />
              <View style={styles.rowLeft}>
                <Text style={styles.actionBannerTitle}>Complete KYC setup</Text>
                <Text style={styles.rowSubtitle}>PAN, e-KYC, bank &amp; nominee (~2 min left)</Text>
              </View>
              <IconChevronRight size={15} color={TOKENS.colors.amber} />
            </Pressable>
          )}
          {failedSipCount > 0 && (
            <Pressable
              onPress={openFundsSip}
              accessibilityRole="button"
              accessibilityLabel="Review SIP debit retry"
              style={({ pressed }) => [styles.actionBannerRow, pressed && styles.rowPressed]}
            >
              <View style={styles.actionAccentBar} />
              <View style={styles.rowLeft}>
                <Text style={styles.actionBannerTitle}>SIP debit requires attention</Text>
                <Text style={styles.rowSubtitle}>Review mandate retry schedule</Text>
              </View>
              <IconChevronRight size={15} color={TOKENS.colors.amber} />
            </Pressable>
          )}
        </View>
      )}

      {/* Hero Balance Block */}
      <View style={styles.heroSection}>
        <View style={styles.heroTopRow}>
          <Text style={styles.heroDateLabel}>
            {activePoint ? activePoint.dateLabel : 'Your portfolio value'}
          </Text>
          <Text style={styles.strategyBadge}>{activeStrategy}</Text>
        </View>

        <MoneyText amount={displayedNetWorth} style={styles.heroBalance} />

        <View style={styles.metricsStack}>
          <View style={styles.metricLine}>
            <MoneyText amount={dayGainINR} signed style={styles.metricPositive} />
            <Text style={styles.metricPositive}>
              {isPrivacyMode ? ' (•••)' : ` (+${dayGainPct.toFixed(2)}%)`}
            </Text>
            <Text style={styles.metricLabel}> Today</Text>
          </View>
          <View style={styles.metricLine}>
            <MoneyText
              amount={totalGainINR}
              signed
              style={styles.metricPositive}
            />
            <Text style={styles.metricPositive}>
              {isPrivacyMode
                ? ' (••• yearly return)'
                : afterTaxNet
                  ? ` (+${(xirrPct - 1.8).toFixed(1)}% after fees & tax)`
                  : ` (+${xirrPct.toFixed(1)}% yearly return)`}
            </Text>
            <Text style={styles.metricLabel}> All time</Text>
          </View>
        </View>
      </View>

      {/* Full-Bleed Scrubbable Chart */}
      <View
        style={styles.chartWrap}
        onLayout={handleChartLayout}
        {...panResponder.panHandlers}
      >
        {!isPrivacyMode && (
          <View style={styles.chartRangeRow} pointerEvents="none">
            <Text style={styles.chartAnchorText}>
              {formatINR(seriesMax, { compact: true })}
            </Text>
            <Text style={styles.chartAnchorText}>
              {formatINR(seriesMin, { compact: true })}
            </Text>
          </View>
        )}
        {chartWidth > 0 && (
          <Svg width={chartWidth} height={CHART_HEIGHT}>
            <Defs>
              <LinearGradient id="sikkaArea" x1="0" y1="0" x2="0" y2="1">
                <Stop offset="0%" stopColor={TOKENS.colors.emerald} stopOpacity={0.14} />
                <Stop offset="100%" stopColor={TOKENS.colors.emerald} stopOpacity={0} />
              </LinearGradient>
            </Defs>

            <Line
              x1={0}
              y1={baselineY}
              x2={chartWidth}
              y2={baselineY}
              stroke={TOKENS.colors.divider}
              strokeWidth={1}
              strokeDasharray="3,4"
            />

            {areaPath !== '' && <Path d={areaPath} fill="url(#sikkaArea)" />}
            {niftyLinePath !== '' && (
              <Path
                d={niftyLinePath}
                stroke={TOKENS.colors.amber}
                strokeWidth={1.5}
                strokeDasharray="4,4"
                fill="none"
              />
            )}
            {linePath !== '' && (
              <Path
                d={linePath}
                stroke={TOKENS.colors.emerald}
                strokeWidth={2}
                fill="none"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            )}

            {activeCoord && (
              <>
                <Line
                  x1={activeCoord.x}
                  y1={8}
                  x2={activeCoord.x}
                  y2={CHART_HEIGHT - 4}
                  stroke={TOKENS.colors.textTertiary}
                  strokeWidth={1}
                  strokeDasharray="2,3"
                />
                <Circle
                  cx={activeCoord.x}
                  cy={activeCoord.y}
                  r={5}
                  fill={TOKENS.colors.emerald}
                  stroke="#FFFFFF"
                  strokeWidth={2}
                />
              </>
            )}
          </Svg>
        )}
      </View>

      {/* Minimal Inline Timeframe Tabs (Robinhood / Wealthfront style) */}
      <View style={styles.timeframeRow}>
        {HORIZONS.map((h) => {
          const active = horizon === h;
          return (
            <Pressable
              key={h}
              onPress={() => {
                triggerSelectionHaptic();
                setHorizon(h);
              }}
              style={[styles.timeframeTab, active && styles.timeframeTabActive]}
            >
              <Text style={[styles.timeframeText, active && styles.timeframeTextActive]}>
                {h}
              </Text>
            </Pressable>
          );
        })}
      </View>

      {/* Benchmark & After-Tax Toggles */}
      <View style={styles.chartMetaRow}>
        <Pressable
          onPress={() => {
            triggerSelectionHaptic();
            setShowNifty((v) => !v);
          }}
          style={[styles.metaChip, showNifty && styles.metaChipActive]}
        >
          <Text style={[styles.metaChipText, showNifty && styles.metaChipTextActive]}>
            {showNifty ? '✓ Compare Nifty 50' : 'Compare Nifty 50'}
          </Text>
        </Pressable>
        <Pressable
          onPress={() => {
            triggerSelectionHaptic();
            setAfterTaxNet((v) => !v);
          }}
          style={[styles.metaChip, afterTaxNet && styles.metaChipActive]}
        >
          <Text style={[styles.metaChipText, afterTaxNet && styles.metaChipTextActive]}>
            {afterTaxNet ? '✓ After fees & tax' : 'After fees & tax'}
          </Text>
        </Pressable>
      </View>

      {/* Action Row */}
      <View style={styles.actionsRow}>
        <PressScale
          onPress={() => {
            triggerImpactHaptic('light');
            openInvestSheet();
          }}
          containerStyle={{ flex: 1 }}
          style={styles.primaryBtn}
        >
          <Text style={styles.primaryBtnText}>Invest More</Text>
        </PressScale>

        <PressScale
          onPress={() => {
            triggerImpactHaptic('light');
            openRebalanceSheet();
          }}
          containerStyle={{ flex: 1 }}
          style={styles.secondaryBtn}
        >
          <Text style={styles.secondaryBtnText}>
            {isDriftActionable ? `Align (${driftPct.toFixed(1)}% off)` : 'Align Portfolio'}
          </Text>
        </PressScale>
      </View>

      {/* Subtle Automation Strip (Only if actionable — zero bulky card clutter) */}
      {(isDriftActionable || ltcgRemaining > 0) && (
        <View style={styles.sectionBlock}>
          <Text style={styles.sectionTitle}>Automation and tax</Text>
          {isDriftActionable && (
            <Pressable
              onPress={() => {
                triggerSelectionHaptic();
                openRebalanceSheet();
              }}
              accessibilityRole="button"
              accessibilityLabel={`Rebalance ready at ${driftPct.toFixed(1)} percent drift`}
              style={({ pressed }) => [
                styles.listRow,
                ltcgRemaining > 0 && styles.rowDivider,
                pressed && styles.rowPressed,
              ]}
            >
              <View style={styles.rowLeft}>
                <Text style={styles.rowTitle}>
                  Rebalance ready at {driftPct.toFixed(1)}% drift
                </Text>
                <Text style={styles.rowSubtitle}>
                  6 whole-share orders prepared with ₹0 net cash needed
                </Text>
              </View>
              <IconChevronRight size={16} color={TOKENS.colors.textTertiary} />
            </Pressable>
          )}
          {ltcgRemaining > 0 && (
            <Pressable
              onPress={() => {
                triggerSelectionHaptic();
                setActiveTab('tax');
              }}
              accessibilityRole="button"
              accessibilityLabel={`${formatINR(ltcgRemaining)} Section 112A quota left`}
              style={({ pressed }) => [styles.listRow, pressed && styles.rowPressed]}
            >
              <View style={styles.rowLeft}>
                <Text style={styles.rowTitle}>
                  {formatINR(ltcgRemaining)} Sec 112A quota left
                </Text>
                <Text style={styles.rowSubtitle}>
                  Tax-free LTCG harvest available before Mar 31
                </Text>
              </View>
              <IconChevronRight size={16} color={TOKENS.colors.textTertiary} />
            </Pressable>
          )}
        </View>
      )}

      {/* Asset Allocation Section (Clean Grouped List) */}
      <View style={styles.sectionBlock}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Asset allocation</Text>
          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              setPortfolioSubTab('holdings');
              setActiveTab('portfolio');
            }}
            accessibilityRole="button"
            accessibilityLabel="View all 14 holdings"
            hitSlop={8}
          >
            <Text style={styles.sectionLink}>View 14 holdings</Text>
          </Pressable>
        </View>

        <View style={styles.allocationBar}>
          {sleeveSummaries.map((item, idx) => (
            <View
              key={item.sleeve}
              style={{
                flex: Math.max(item.pct, 1),
                height: 6,
                backgroundColor: item.color,
                marginRight: idx < sleeveSummaries.length - 1 ? 2 : 0,
                borderRadius: 3,
              }}
            />
          ))}
        </View>

        {sleeveSummaries.map((item, idx) => (
          <Pressable
            key={item.sleeve}
            onPress={() => {
              triggerSelectionHaptic();
              setPortfolioSubTab('holdings');
              setActiveTab('portfolio');
            }}
            style={({ pressed }) => [
              styles.listRow,
              idx < sleeveSummaries.length - 1 && styles.rowDivider,
              pressed && styles.rowPressed,
            ]}
          >
            <View style={[styles.sleeveSwatch, { backgroundColor: item.color }]} />
            <View style={styles.rowLeft}>
              <Text style={styles.rowTitle}>{item.sleeve}</Text>
              <Text style={styles.rowSubtitle}>{item.subtitle}</Text>
            </View>
            <View style={styles.rowRight}>
              <MoneyText amount={item.valueINR} style={styles.rowAmount} />
              <Text style={styles.rowMeta}>{item.pct}%</Text>
            </View>
            <IconChevronRight size={15} color={TOKENS.colors.textTertiary} />
          </Pressable>
        ))}
      </View>

      {/* Planning & Tools — Clean Native List */}
      <View style={styles.sectionBlock}>
        <Text style={styles.sectionTitle}>Planning &amp; tools</Text>
        {[
          { title: 'Wealth calculators', sub: 'SIP, goal & tax-saving projections', onPress: openCalculators },
          { title: 'SIP & monthly plans', sub: 'Manage schedules, pause or skip', onPress: openFundsSip },
          { title: 'Find your risk fit', sub: '7-step check to match your basket', onPress: openRiskProfile },
          { title: 'Simple investing guide', sub: 'Plain-language glossary (EN / HI)', onPress: openInvestorEducation },
        ].map((item, idx, arr) => (
          <Pressable
            key={item.title}
            onPress={() => {
              triggerSelectionHaptic();
              item.onPress();
            }}
            style={({ pressed }) => [
              styles.listRow,
              idx < arr.length - 1 && styles.rowDivider,
              pressed && styles.rowPressed,
            ]}
          >
            <View style={styles.rowLeft}>
              <Text style={styles.rowTitle}>{item.title}</Text>
              <Text style={styles.rowSubtitle}>{item.sub}</Text>
            </View>
            <IconChevronRight size={15} color={TOKENS.colors.textTertiary} />
          </Pressable>
        ))}
      </View>

      {/* Daily Brief — Editorial Hairline List */}
      <View style={styles.sectionBlock}>
        <Text style={styles.sectionTitle}>Daily brief</Text>
        <View style={styles.briefList}>
          <Text style={styles.briefLine}>Indian markets (Nifty 50) held steady near 24,620, led by banking and healthcare.</Text>
          <Text style={styles.briefLine}>Government bond rates dipped slightly to 6.81% with comfortable market liquidity.</Text>
          <Text style={styles.briefLine}>Gold prices held firm while the rupee traded near 84.45 per USD.</Text>
          <Text style={styles.briefPortfolioLine}>
            Your portfolio ({activeStrategy}) is {driftPct.toFixed(1)}% off target. You can save up to ₹10,325 in long-term tax this year.
          </Text>
        </View>
      </View>

      {/* Outside Investments */}
      <View style={styles.sectionBlock}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Outside investments</Text>
          <Pressable onPress={openImportCas} hitSlop={8}>
            <Text style={styles.sectionLink}>Add external funds</Text>
          </Pressable>
        </View>
        {outsideAssets.map((row, idx) => (
          <Pressable
            key={row.id}
            onPress={openImportCas}
            style={({ pressed }) => [
              styles.listRow,
              idx < outsideAssets.length - 1 && styles.rowDivider,
              pressed && styles.rowPressed,
            ]}
          >
            <View style={styles.rowLeft}>
              <Text style={styles.rowTitle}>{row.assetClass}</Text>
              <Text style={styles.rowSubtitle}>
                {row.countLabel} via {row.source}, {row.syncedLabel.toLowerCase()}
              </Text>
            </View>
            <View style={styles.rowRight}>
              <MoneyText amount={row.valueINR} style={styles.rowAmount} />
            </View>
            <IconChevronRight size={15} color={TOKENS.colors.textTertiary} />
          </Pressable>
        ))}
      </View>

      {/* Recent Activity */}
      <View style={styles.sectionBlock}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Recent activity</Text>
          <Pressable
            onPress={() => {
              triggerSelectionHaptic();
              setPortfolioSubTab('activity');
              setActiveTab('portfolio');
            }}
            accessibilityRole="button"
            accessibilityLabel="See all recent activity"
            hitSlop={8}
          >
            <Text style={styles.sectionLink}>See all</Text>
          </Pressable>
        </View>

        {recentActivity.map((item, idx) => (
          <View
            key={item.id}
            style={[
              styles.listRow,
              idx < recentActivity.length - 1 && styles.rowDivider,
            ]}
          >
            <View style={styles.rowLeft}>
              <Text style={styles.rowTitle} numberOfLines={1}>
                {item.title}
              </Text>
              <Text style={styles.rowSubtitle} numberOfLines={1}>
                {item.dateLabel} · {item.subtitle}
              </Text>
            </View>
            <View style={styles.rowRight}>
              {typeof item.amountINR === 'number' && (
                <MoneyText amount={item.amountINR} style={styles.rowAmount} />
              )}
              <Text style={styles.activityStatus}>{item.status}</Text>
            </View>
          </View>
        ))}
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
    paddingTop: 12,
    paddingBottom: 28,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: TOKENS.spacing.screen,
    marginBottom: 18,
  },
  wordmark: {
    fontSize: 18,
    fontWeight: '700',
    letterSpacing: -0.45,
    color: TOKENS.colors.textPrimary,
  },
  custodyRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginTop: 2,
  },
  custodyCaption: {
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  offlineTag: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  actionStripWrap: {
    paddingHorizontal: TOKENS.spacing.screen,
    marginBottom: 14,
  },
  actionBannerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
    gap: 10,
  },
  actionAccentBar: {
    width: 3,
    height: 28,
    borderRadius: 2,
    backgroundColor: TOKENS.colors.amber,
  },
  actionBannerTitle: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.amber,
  },
  chartMetaRow: {
    flexDirection: 'row',
    gap: 18,
    paddingHorizontal: TOKENS.spacing.screen,
    marginTop: 6,
    marginBottom: 14,
  },
  metaChip: {
    paddingVertical: 4,
    borderBottomWidth: 1.5,
    borderBottomColor: 'transparent',
  },
  metaChipActive: {
    borderBottomColor: TOKENS.colors.emerald,
  },
  metaChipText: {
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  metaChipTextActive: {
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  briefList: {
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
    paddingTop: 10,
    gap: 8,
  },
  briefLine: {
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textSecondary,
  },
  briefPortfolioLine: {
    fontSize: 13,
    lineHeight: 19,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
    marginTop: 2,
  },
  headerRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  iconBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  heroSection: {
    paddingHorizontal: TOKENS.spacing.screen,
  },
  heroTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  heroDateLabel: {
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  strategyBadge: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  heroBalance: {
    fontSize: 36,
    lineHeight: 42,
    fontWeight: '700',
    letterSpacing: -1.2,
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  metricsStack: {
    marginTop: 6,
    gap: 2,
  },
  metricLine: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  metricPositive: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  metricLabel: {
    fontSize: 12,
    color: TOKENS.colors.textTertiary,
  },
  chartWrap: {
    marginTop: 12,
    height: CHART_HEIGHT,
    width: '100%',
    position: 'relative',
  },
  chartRangeRow: {
    position: 'absolute',
    left: TOKENS.spacing.screen,
    top: 4,
    bottom: 4,
    justifyContent: 'space-between',
    zIndex: 2,
  },
  chartAnchorText: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  timeframeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: TOKENS.spacing.screen,
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
    marginBottom: 18,
  },
  timeframeTab: {
    paddingVertical: 10,
    paddingHorizontal: 14,
    borderBottomWidth: 2,
    borderBottomColor: 'transparent',
  },
  timeframeTabActive: {
    borderBottomColor: TOKENS.colors.emerald,
  },
  timeframeText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  timeframeTextActive: {
    color: TOKENS.colors.emerald,
  },
  actionsRow: {
    flexDirection: 'row',
    paddingHorizontal: TOKENS.spacing.screen,
    gap: 10,
    marginBottom: 24,
  },
  primaryBtn: {
    flex: 1,
    height: 46,
    paddingHorizontal: 18,
    borderRadius: 10,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryBtnText: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  secondaryBtn: {
    flex: 1,
    height: 46,
    paddingHorizontal: 18,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    backgroundColor: TOKENS.colors.card,
    alignItems: 'center',
    justifyContent: 'center',
  },
  secondaryBtnText: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  sectionBlock: {
    paddingHorizontal: TOKENS.spacing.screen,
    marginBottom: 24,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  sectionTitle: {
    fontSize: 15,
    fontWeight: '600',
    letterSpacing: -0.2,
    color: TOKENS.colors.textPrimary,
    marginBottom: 6,
  },
  sectionLink: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
    marginBottom: 6,
  },
  allocationBar: {
    flexDirection: 'row',
    marginBottom: 10,
  },
  listRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 13,
    gap: 12,
  },
  rowDivider: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  rowPressed: {
    opacity: 0.65,
  },
  sleeveSwatch: {
    width: 10,
    height: 10,
    borderRadius: 3,
  },
  rowLeft: {
    flex: 1,
    minWidth: 0,
  },
  rowTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  rowSubtitle: {
    marginTop: 2,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  rowRight: {
    alignItems: 'flex-end',
  },
  rowAmount: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  rowMeta: {
    marginTop: 2,
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  activityStatus: {
    marginTop: 2,
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
});
