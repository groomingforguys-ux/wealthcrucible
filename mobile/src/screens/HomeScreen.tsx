import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { PrimaryAction } from '../components/Buttons';
import { SegmentedPill } from '../components/Buttons';
import { CompareChart } from '../components/CompareChart';
import {
  IconArrow,
  IconDemat,
  IconDrift,
  IconEye,
  IconEyeOff,
  IconLockSovereign,
  IconSparkline,
} from '../components/Icons';
import { PressScale } from '../components/PressScale';
import {
  MOCK_HOLDINGS,
  MOCK_PERFORMANCE,
  MOCK_PORTFOLIO,
  MOCK_REBALANCE_PROPOSAL,
} from '../data/mockData';
import {
  fetchBacktestData,
  fetchHoldingsFromModel,
  fetchMarketStatus,
  MarketStatusResponse,
} from '../lib/api';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';
import { ChartPoint, HoldingItem } from '../types';

interface HomeScreenProps {
  hideBalances: boolean;
  onToggleHide: () => void;
  onOpenRebalance: () => void;
  onOpenHoldings: () => void;
  rebalanceReady: boolean;
}

const TIME_HORIZONS = ['1M', '3M', '1Y', '3Y', '5Y', 'MAX'];

export const HomeScreen: React.FC<HomeScreenProps> = ({
  hideBalances,
  onToggleHide,
  onOpenRebalance,
  onOpenHoldings,
  rebalanceReady,
}) => {
  const [timeHorizon, setTimeHorizon] = useState(3); // default: 3Y
  const [holdings, setHoldings] = useState<HoldingItem[]>(MOCK_HOLDINGS);
  const [totalValue, setTotalValue] = useState<number>(MOCK_PORTFOLIO.totalValue);
  const [chartsByHorizon, setChartsByHorizon] = useState<Record<string, ChartPoint[]>>({});
  const [marketStatus, setMarketStatus] = useState<MarketStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    const [hRes, bRes, mRes] = await Promise.all([
      fetchHoldingsFromModel(),
      fetchBacktestData(),
      fetchMarketStatus(),
    ]);
    setHoldings(hRes.holdings);
    setTotalValue(hRes.totalValue);
    setChartsByHorizon(bRes.chartsByHorizon);
    setMarketStatus(mRes.data);
    setIsOffline(!hRes.live || !bRes.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const preview = holdings.slice(0, 5);
  const activeHorizonKey = TIME_HORIZONS[timeHorizon] ?? '3Y';
  const activeSeries = chartsByHorizon[activeHorizonKey] ?? MOCK_PERFORMANCE;

  const dailyGainVal = hideBalances ? '••••' : `+${MOCK_PORTFOLIO.daysGainPct}%`;
  const dailyGainINR = hideBalances ? null : formatINR(MOCK_PORTFOLIO.daysGainINR);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      {/* ======================================================================
          HERO NET WORTH CARD — Sovereign custody, gold hairline, sparkline
          ====================================================================== */}
      <View style={styles.hero}>
        {/* Top row: label + privacy eye + sparkline */}
        <View style={styles.heroTop}>
          <View style={styles.heroTopLeft}>
            <Text style={styles.cardLabel}>Demat net worth</Text>
            <View style={styles.sovereigntyRow}>
              <IconLockSovereign size={11} color={COLORS.emerald} />
              <Text style={styles.sovereigntyText}>
                Sovereign custody · CDSL{marketStatus ? ` · ${marketStatus.is_open ? 'NSE Live' : 'AMO Window'}` : ''}
              </Text>
            </View>
          </View>
          <View style={styles.heroTopRight}>
            {loading ? (
              <ActivityIndicator size="small" color={COLORS.gold} style={{ marginRight: 6 }} />
            ) : isOffline ? (
              <PressScale onPress={loadData} style={styles.offlinePill}>
                <Text style={styles.offlinePillText}>Cached · Retry</Text>
              </PressScale>
            ) : null}
            <IconSparkline size={20} color={COLORS.emerald} />
            <PressScale onPress={onToggleHide} style={styles.eyeBtn}>
              {hideBalances ? (
                <IconEyeOff size={16} color={COLORS.muted} />
              ) : (
                <IconEye size={16} color={COLORS.muted} />
              )}
            </PressScale>
          </View>
        </View>

        {/* Net worth with tabular figures */}
        <Text style={[styles.netWorth, { fontVariant: ['tabular-nums'] }]}>
          {hideBalances ? '••••••••' : formatINR(totalValue)}
        </Text>

        {/* Daily gain chip + XIRR */}
        <View style={styles.returnsRow}>
          <View style={styles.gainChip}>
            <Text style={[styles.gainChipValue, { fontVariant: ['tabular-nums'] }]}>
              {dailyGainVal}
            </Text>
            {dailyGainINR && (
              <Text style={styles.gainChipINR}>
                {dailyGainINR} today
              </Text>
            )}
          </View>
          <View style={styles.xirrRow}>
            <Text style={styles.xirrLabel}>XIRR</Text>
            <Text style={[styles.xirrValue, { fontVariant: ['tabular-nums'] }]}>
              {hideBalances ? '••••' : `+${MOCK_PORTFOLIO.xirrPct}%`}
            </Text>
          </View>
        </View>

        {/* Gold hairline divider */}
        <View style={styles.goldHairline} />

        {/* Time horizon pills + sparkline chart */}
        <View style={styles.chartSection}>
          <SegmentedPill
            options={TIME_HORIZONS}
            selectedIndex={timeHorizon}
            onSelect={setTimeHorizon}
            style={styles.timeHorizon}
          />
          <View style={styles.chartWrap}>
            <CompareChart series={activeSeries} hidden={hideBalances} />
          </View>
        </View>

        {/* Rebalance CTA or Worth-It gate */}
        {rebalanceReady ? (
          <PrimaryAction label="Confirm rebalance" onPress={onOpenRebalance} />
        ) : (
          <View style={styles.idleCard}>
            <View style={styles.idleIconRow}>
              <IconLockSovereign size={14} color={COLORS.emerald} />
              <Text style={styles.idleText}>
                No rebalance due. Drift is inside the Worth-It gate.
              </Text>
            </View>
          </View>
        )}
      </View>

      {/* ======================================================================
          ALLOCATION TRACK
          ====================================================================== */}
      <View style={styles.sectionCard}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Allocation</Text>
          <Text style={styles.sectionMeta}>Sikka CORE mandate</Text>
        </View>
        <View style={styles.allocationTrack}>
          <View
            style={[
              styles.allocFill,
              {
                width: `${MOCK_PORTFOLIO.allocation.equityPct}%`,
                backgroundColor: COLORS.emerald,
              },
            ]}
          />
          <View
            style={[
              styles.allocFill,
              {
                width: `${MOCK_PORTFOLIO.allocation.debtGSecPct}%`,
                backgroundColor: COLORS.gold,
              },
            ]}
          />
          <View
            style={[
              styles.allocFill,
              {
                width: `${MOCK_PORTFOLIO.allocation.cashSweepPct}%`,
                backgroundColor: COLORS.sage,
              },
            ]}
          />
        </View>
        <View style={styles.allocLegendRow}>
          <Text style={styles.legendLabel}>
            Equity {MOCK_PORTFOLIO.allocation.equityPct}%
          </Text>
          <Text style={styles.legendLabel}>
            G-Sec {MOCK_PORTFOLIO.allocation.debtGSecPct}%
          </Text>
          <Text style={styles.legendLabel}>
            Cash {MOCK_PORTFOLIO.allocation.cashSweepPct}%
          </Text>
        </View>
      </View>

      {/* ======================================================================
          HOLDINGS PREVIEW — Lot-level with drift bands
          ====================================================================== */}
      <View style={styles.sectionCard}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Holdings</Text>
          <PressScale onPress={onOpenHoldings} style={styles.seeAll}>
            <Text style={styles.seeAllText}>See all</Text>
            <IconArrow size={12} color={COLORS.goldDark} />
          </PressScale>
        </View>

        {preview.map((h, idx) => (
          <View
            key={h.ticker}
            style={[styles.holdingRow, idx !== preview.length - 1 && styles.rowBorder]}
          >
            <View style={styles.holdingLeft}>
              <View style={styles.holdingTickerRow}>
                <Text
                  style={[
                    styles.holdingTicker,
                    { fontVariant: ['tabular-nums'] },
                  ]}
                >
                  {h.ticker}
                </Text>
                <View style={styles.driftBand}>
                  <IconDrift size={8} color={COLORS.sage} />
                  <Text style={styles.driftText}>
                    {h.driftBand ?? '±2.5%'}
                  </Text>
                </View>
              </View>
              <Text style={styles.holdingName}>{h.name}</Text>
              <Text style={styles.holdingQty}>
                {h.shares} shares · avg{' '}
                {hideBalances ? '••••' : formatINR(h.avgBuyPrice)}
              </Text>
            </View>
            <View style={styles.holdingRight}>
              <Text
                style={[
                  styles.holdingValue,
                  { fontVariant: ['tabular-nums'] },
                ]}
              >
                {hideBalances ? '••••' : formatINR(h.shares * h.currentPrice)}
              </Text>
              <Text
                style={[
                  styles.gainText,
                  { fontVariant: ['tabular-nums'] },
                ]}
              >
                {hideBalances ? '••••' : `+${h.unrealizedGainPct}%`}
              </Text>
            </View>
          </View>
        ))}
      </View>

      {/* ======================================================================
          FOOTER NOTE — Drift + net value
          ====================================================================== */}
      {rebalanceReady && (
        <View style={styles.footNoteCard}>
          <View style={styles.footNoteRow}>
            <IconDrift size={12} color={COLORS.goldDark} />
            <Text style={styles.footNote}>
              Drift {MOCK_REBALANCE_PROPOSAL.driftPct}% · net{' '}
              <Text style={styles.footNoteGain}>
                +{formatINR(MOCK_REBALANCE_PROPOSAL.netClientGain)}
              </Text>{' '}
              after STT
            </Text>
          </View>
        </View>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.cream,
  },
  content: {
    padding: SPACING.md,
    gap: SPACING.md,
    paddingBottom: 40,
  },

  /* Hero Card */
  hero: {
    ...CARD,
    padding: SPACING.lg,
    gap: 12,
    // Gold hairline top accent
    borderTopWidth: 1.5,
    borderTopColor: COLORS.goldBorder,
  },
  heroTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  heroTopLeft: {
    flex: 1,
  },
  cardLabel: {
    ...TYPE.label,
    color: COLORS.goldDark,
    marginBottom: 2,
  },
  sovereigntyRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  sovereigntyText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10.5,
    color: COLORS.emerald,
    letterSpacing: 0.2,
  },
  heroTopRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  offlinePill: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADIUS.pill,
  },
  offlinePillText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9.5,
    color: COLORS.goldDark,
  },
  eyeBtn: {
    width: 36,
    height: 36,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: -4,
  },
  netWorth: {
    ...TYPE.metric,
    fontSize: 36,
    color: COLORS.green,
    letterSpacing: -0.5,
  },
  returnsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  gainChip: {
    flexDirection: 'column',
    backgroundColor: COLORS.emeraldSoft,
    borderWidth: 1,
    borderColor: COLORS.emeraldBorder,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: RADIUS.pill,
    gap: 1,
  },
  gainChipValue: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 14,
    color: COLORS.emerald,
  },
  gainChipINR: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10,
    color: COLORS.emerald,
    opacity: 0.8,
    fontVariant: ['tabular-nums'],
  },
  xirrRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 6,
  },
  xirrLabel: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.muted,
  },
  xirrValue: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 14,
    color: COLORS.emerald,
  },
  goldHairline: {
    height: 1,
    backgroundColor: COLORS.goldBorder,
    opacity: 0.35,
  },
  chartSection: {
    gap: 8,
  },
  timeHorizon: {
    alignSelf: 'flex-start',
  },
  chartWrap: {
    marginTop: 4,
    marginBottom: 4,
  },
  idleCard: {
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.md,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  idleIconRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  idleText: {
    ...TYPE.caption,
    color: COLORS.body,
  },

  /* Section Cards */
  sectionCard: {
    ...CARD,
  },
  sectionTitle: {
    ...TYPE.section,
    marginBottom: 4,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  sectionMeta: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.muted,
  },
  seeAll: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    minHeight: 44,
    paddingLeft: 8,
  },
  seeAllText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 12,
    color: COLORS.goldDark,
  },
  allocationTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 4,
    overflow: 'hidden',
    marginBottom: 10,
  },
  allocFill: {
    height: '100%',
  },
  allocLegendRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  legendLabel: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },

  /* Holdings Row */
  holdingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
  },
  rowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: COLORS.line,
  },
  holdingLeft: {
    flex: 1,
    paddingRight: 8,
  },
  holdingTickerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginBottom: 2,
  },
  holdingTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 14,
    color: COLORS.green,
  },
  holdingName: {
    fontFamily: FONTS.sans,
    fontSize: 11.5,
    color: COLORS.body,
  },
  holdingQty: {
    fontFamily: FONTS.sans,
    fontSize: 10.5,
    color: COLORS.dim,
    marginTop: 1,
    fontVariant: ['tabular-nums'],
  },
  driftBand: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 2,
  },
  driftText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 9,
    color: COLORS.sage,
    letterSpacing: 0.2,
  },
  holdingRight: {
    alignItems: 'flex-end',
  },
  holdingValue: {
    fontFamily: FONTS.serifRegular,
    fontSize: 15,
    color: COLORS.green,
  },
  gainText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 11.5,
    color: COLORS.emerald,
  },

  /* Footer Note */
  footNoteCard: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    borderRadius: RADIUS.md,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  footNoteRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  footNote: {
    fontFamily: FONTS.sans,
    fontSize: 11,
    color: COLORS.body,
  },
  footNoteGain: {
    fontFamily: FONTS.sansSemibold,
    color: COLORS.emerald,
  },
});
