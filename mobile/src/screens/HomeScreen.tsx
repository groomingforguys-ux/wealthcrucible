import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { PrimaryAction, SecondaryGhost } from '../components/Buttons';
import { SegmentedPill } from '../components/Buttons';
import { CompareChart } from '../components/CompareChart';
import {
  IconArrow,
  IconDrift,
  IconEye,
  IconEyeOff,
  IconLockSovereign,
  IconSparkline,
  IconTriangle,
} from '../components/Icons';
import { PressScale } from '../components/PressScale';
import {
  MOCK_HOLDINGS,
  MOCK_PERFORMANCE,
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
import { ChartPoint, HoldingItem, PersonaliseResult, PortfolioMode } from '../types';

interface HomeScreenProps {
  hideBalances: boolean;
  onToggleHide: () => void;
  mode: PortfolioMode;
  onToggleSimulation: () => void;
  onOpenPersonalise: () => void;
  onOpenCustody: () => void;
  onOpenRebalance: () => void;
  onOpenPortfolio: () => void;
  personalised: PersonaliseResult | null;
  rebalanceReady: boolean;
}

const TIME_HORIZONS = ['1M', '3M', '1Y', '3Y', '5Y', 'MAX'];

export const HomeScreen: React.FC<HomeScreenProps> = ({
  hideBalances,
  onToggleHide,
  mode,
  onToggleSimulation,
  onOpenPersonalise,
  onOpenCustody,
  onOpenRebalance,
  onOpenPortfolio,
  personalised,
  rebalanceReady,
}) => {
  const [timeHorizon, setTimeHorizon] = useState(3); // default: 3Y
  const [holdings, setHoldings] = useState<HoldingItem[]>(MOCK_HOLDINGS);
  const [simTotalValue, setSimTotalValue] = useState<number>(2500000);
  const [chartsByHorizon, setChartsByHorizon] = useState<Record<string, ChartPoint[]>>({});
  const [marketStatus, setMarketStatus] = useState<MarketStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    const [hRes, bRes, mRes] = await Promise.all([
      fetchHoldingsFromModel(2500000),
      fetchBacktestData(),
      fetchMarketStatus(),
    ]);
    setHoldings(hRes.holdings);
    setSimTotalValue(hRes.totalValue);
    setChartsByHorizon(bRes.chartsByHorizon);
    setMarketStatus(mRes.data);
    setIsOffline(!hRes.live || !bRes.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const activeHorizonKey = TIME_HORIZONS[timeHorizon] ?? '3Y';
  const activeSeries = chartsByHorizon[activeHorizonKey] ?? MOCK_PERFORMANCE;

  const isSetup = mode === 'setup';
  const displayCorpus =
    mode === 'personalised' && personalised
      ? personalised.proposal.total_buy_value
      : mode === 'simulation'
        ? simTotalValue
        : 0;

  const previewHoldings: HoldingItem[] =
    mode === 'personalised' && personalised
      ? personalised.equity_buys.slice(0, 5).map((b) => ({
          ticker: b.ticker,
          name: b.name,
          shares: b.shares,
          avgBuyPrice: b.cmp_inr,
          currentPrice: b.cmp_inr,
          unrealizedGainPct: 0,
          unrealizedGainINR: 0,
          basket: (personalised.suitability.assigned_basket as 'SHIELD' | 'CORE' | 'EDGE') || 'CORE',
          depository: 'CDSL',
          driftBand: '±2.5%',
        }))
      : holdings.slice(0, 5);

  const eqPct = personalised ? personalised.allocation.equity_pct : 70;
  const debtPct = personalised ? personalised.allocation.debt_pct : 20;
  const goldPct = personalised ? personalised.allocation.gold_pct : 10;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      {/* ======================================================================
          STATUS BANNER — Honest Setup / Simulation / Personalised State
          ====================================================================== */}
      <View style={styles.statusBanner}>
        <View style={styles.statusLeft}>
          <View style={[styles.statusDot, mode !== 'setup' && styles.statusDotActive]} />
          <Text style={styles.statusText}>
            {mode === 'setup'
              ? 'No Demat Linked · Setup Mode'
              : mode === 'simulation'
                ? 'SIMULATION · Model Portfolio (No Broker Linked)'
                : `PERSONALISED · Sikka ${personalised?.suitability.assigned_basket ?? 'CORE'} Mandate`}
          </Text>
        </View>
        <PressScale onPress={onToggleSimulation} style={styles.simToggleBtn}>
          <Text style={styles.simToggleText}>
            {mode === 'simulation' ? 'Exit Sim' : 'Load Model Sim'}
          </Text>
        </PressScale>
      </View>

      {/* ======================================================================
          HERO COMMAND CARD
          ====================================================================== */}
      <View style={styles.hero}>
        <View style={styles.heroTop}>
          <View style={styles.heroTopLeft}>
            <Text style={styles.cardLabel}>
              {isSetup ? 'Demat Custody' : mode === 'simulation' ? 'Simulated Model Book' : 'Target Mandate Corpus'}
            </Text>
            <View style={styles.sovereigntyRow}>
              <IconLockSovereign size={11} color={COLORS.emerald} />
              <Text style={styles.sovereigntyText}>
                Direct Demat · {marketStatus ? (marketStatus.is_open ? 'NSE Live' : 'AMO Window') : 'NSE/BSE'}
              </Text>
            </View>
          </View>
          <View style={styles.heroTopRight}>
            {loading ? (
              <ActivityIndicator size="small" color={COLORS.gold} style={{ marginRight: 4 }} />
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

        {isSetup ? (
          <View style={styles.setupBox}>
            <Text style={styles.setupTitle}>Link your Demat or build a mandate</Text>
            <Text style={styles.setupSub}>
              Sikka Wealth never fabricates portfolio balances. Connect Zerodha, Dhan, or Angel One for live holdings, or synthesise a personalised mandate below.
            </Text>
            <View style={styles.setupActions}>
              <PrimaryAction label="Personalise Portfolio" onPress={onOpenPersonalise} />
              <SecondaryGhost
                label="Connect Broker (Zerodha / Dhan / Angel One)"
                onPress={onOpenCustody}
                showArrow
              />
            </View>
          </View>
        ) : (
          <>
            <Text style={[styles.netWorth, { fontVariant: ['tabular-nums'] }]}>
              {hideBalances ? '••••••••' : formatINR(displayCorpus)}
            </Text>
            <View style={styles.returnsRow}>
              <View style={styles.gainChip}>
                <Text style={styles.gainChipValue}>
                  {mode === 'simulation' ? 'Model Benchmark' : 'Whole-Share Ready'}
                </Text>
              </View>
              {personalised?.published_metrics?.cagr_5y_pct ? (
                <View style={styles.xirrRow}>
                  <Text style={styles.xirrLabel}>5Y Backtest</Text>
                  <Text style={styles.xirrValue}>
                    {hideBalances ? '••••' : `+${personalised.published_metrics.cagr_5y_pct}%`}
                  </Text>
                </View>
              ) : null}
            </View>
          </>
        )}

        <View style={styles.goldHairline} />

        {/* Benchmark comparison chart */}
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

        {/* 1-Tap Rebalance CTA */}
        {rebalanceReady ? (
          <PrimaryAction label="1-Tap Rebalance Preview" onPress={onOpenRebalance} />
        ) : (
          <View style={styles.idleCard}>
            <View style={styles.idleIconRow}>
              <IconLockSovereign size={14} color={COLORS.emerald} />
              <Text style={styles.idleText}>
                Drift is inside the Worth-It gate. No unnecessary churn.
              </Text>
            </View>
          </View>
        )}
      </View>

      {/* ======================================================================
          ACTIONABLE HEALTH & TAX-LEAK ALERTS
          ====================================================================== */}
      <View style={styles.alertsRow}>
        <PressScale style={styles.alertCard} onPress={onOpenCustody}>
          <View style={styles.alertHead}>
            <IconTriangle size={12} color={COLORS.goldDark} />
            <Text style={styles.alertEyebrow}>Tax-Leak Guard</Text>
          </View>
          <Text style={styles.alertTitle}>₹1,25,000 LTCG Quota</Text>
          <Text style={styles.alertSub}>Harvest tax-free Section 112A gains before 31 Mar.</Text>
        </PressScale>

        <PressScale style={styles.alertCard} onPress={onOpenPersonalise}>
          <View style={styles.alertHead}>
            <IconDrift size={12} color={COLORS.emerald} />
            <Text style={styles.alertEyebrow}>Portfolio Health</Text>
          </View>
          <Text style={styles.alertTitle}>ESOP Lockout Active</Text>
          <Text style={styles.alertSub}>Prevent over-concentration in employer stock.</Text>
        </PressScale>
      </View>

      {/* ======================================================================
          ALLOCATION TRACK
          ====================================================================== */}
      <View style={styles.sectionCard}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Target Allocation</Text>
          <Text style={styles.sectionMeta}>
            {personalised ? `Sikka ${personalised.suitability.assigned_basket}` : 'Sikka CORE model'}
          </Text>
        </View>
        <View style={styles.allocationTrack}>
          <View style={[styles.allocFill, { width: `${eqPct}%`, backgroundColor: COLORS.emerald }]} />
          <View style={[styles.allocFill, { width: `${debtPct}%`, backgroundColor: COLORS.gold }]} />
          <View style={[styles.allocFill, { width: `${goldPct}%`, backgroundColor: COLORS.sage }]} />
        </View>
        <View style={styles.allocLegendRow}>
          <Text style={styles.legendLabel}>Equity {eqPct}%</Text>
          <Text style={styles.legendLabel}>Debt / G-Sec {debtPct}%</Text>
          <Text style={styles.legendLabel}>Gold / Cash {goldPct}%</Text>
        </View>
      </View>

      {/* ======================================================================
          MODEL / PERSONALISED HOLDINGS PREVIEW
          ====================================================================== */}
      {!isSetup && (
        <View style={styles.sectionCard}>
          <View style={styles.sectionHeaderRow}>
            <Text style={styles.sectionTitle}>
              {mode === 'personalised' ? 'Personalised Scrips' : 'Simulated Model Scrips'}
            </Text>
            <PressScale onPress={onOpenPortfolio} style={styles.seeAll}>
              <Text style={styles.seeAllText}>Inspect all</Text>
              <IconArrow size={12} color={COLORS.goldDark} />
            </PressScale>
          </View>

          {previewHoldings.map((h, idx) => (
            <View
              key={h.ticker}
              style={[styles.holdingRow, idx !== previewHoldings.length - 1 && styles.rowBorder]}
            >
              <View style={styles.holdingLeft}>
                <View style={styles.holdingTickerRow}>
                  <Text style={styles.holdingTicker}>{h.ticker}</Text>
                  <View style={styles.driftBand}>
                    <IconDrift size={8} color={COLORS.sage} />
                    <Text style={styles.driftText}>{h.driftBand ?? '±2.5%'}</Text>
                  </View>
                </View>
                <Text style={styles.holdingName}>{h.name}</Text>
                <Text style={styles.holdingQty}>
                  {h.shares} shares · CMP {hideBalances ? '••••' : formatINR(h.currentPrice)}
                </Text>
              </View>
              <View style={styles.holdingRight}>
                <Text style={styles.holdingValue}>
                  {hideBalances ? '••••' : formatINR(h.shares * h.currentPrice)}
                </Text>
                <Text style={styles.gainText}>{h.basket}</Text>
              </View>
            </View>
          ))}
        </View>
      )}

      {rebalanceReady && (
        <View style={styles.footNoteCard}>
          <View style={styles.footNoteRow}>
            <IconDrift size={12} color={COLORS.goldDark} />
            <Text style={styles.footNote}>
              Model drift {MOCK_REBALANCE_PROPOSAL.driftPct}% · est. net{' '}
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
  container: { flex: 1, backgroundColor: COLORS.cream },
  content: { padding: SPACING.md, gap: SPACING.md, paddingBottom: 40 },
  statusBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    borderRadius: RADIUS.md,
    paddingHorizontal: 12,
    paddingVertical: 8,
    gap: 8,
  },
  statusLeft: { flexDirection: 'row', alignItems: 'center', gap: 8, flex: 1 },
  statusDot: { width: 7, height: 7, borderRadius: 3.5, backgroundColor: COLORS.gold },
  statusDotActive: { backgroundColor: COLORS.emerald },
  statusText: { fontFamily: FONTS.sansSemibold, fontSize: 11, color: COLORS.green, flexShrink: 1 },
  simToggleBtn: {
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.pill,
    paddingHorizontal: 10,
    paddingVertical: 5,
  },
  simToggleText: { fontFamily: FONTS.sansSemibold, fontSize: 10.5, color: COLORS.goldDark },

  hero: {
    ...CARD,
    padding: SPACING.lg,
    gap: 12,
    borderTopWidth: 1.5,
    borderTopColor: COLORS.goldBorder,
  },
  heroTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start' },
  heroTopLeft: { flex: 1 },
  cardLabel: { ...TYPE.label, color: COLORS.goldDark, marginBottom: 2 },
  sovereigntyRow: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  sovereigntyText: { fontFamily: FONTS.sansMedium, fontSize: 10.5, color: COLORS.emerald },
  heroTopRight: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  offlinePill: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADIUS.pill,
  },
  offlinePillText: { fontFamily: FONTS.sansSemibold, fontSize: 9.5, color: COLORS.goldDark },
  eyeBtn: { width: 36, height: 36, alignItems: 'center', justifyContent: 'center', marginRight: -4 },
  setupBox: { gap: 10, paddingVertical: 4 },
  setupTitle: { ...TYPE.title, fontSize: 20 },
  setupSub: { ...TYPE.body, fontSize: 12.5 },
  setupActions: { gap: 8, marginTop: 4 },
  netWorth: { ...TYPE.metric, fontSize: 34, color: COLORS.green, letterSpacing: -0.5 },
  returnsRow: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  gainChip: {
    backgroundColor: COLORS.emeraldSoft,
    borderWidth: 1,
    borderColor: COLORS.emeraldBorder,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: RADIUS.pill,
  },
  gainChipValue: { fontFamily: FONTS.sansSemibold, fontSize: 11, color: COLORS.emerald },
  xirrRow: { flexDirection: 'row', alignItems: 'baseline', gap: 6 },
  xirrLabel: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.muted },
  xirrValue: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.emerald,
    fontVariant: ['tabular-nums'],
  },
  goldHairline: { height: 1, backgroundColor: COLORS.goldBorder, opacity: 0.35 },
  chartSection: { gap: 8 },
  timeHorizon: { alignSelf: 'flex-start' },
  chartWrap: { marginTop: 4, marginBottom: 4 },
  idleCard: {
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.md,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  idleIconRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  idleText: { ...TYPE.caption, color: COLORS.body },

  alertsRow: { flexDirection: 'row', gap: 10 },
  alertCard: {
    ...CARD,
    flex: 1,
    padding: 12,
    gap: 4,
  },
  alertHead: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  alertEyebrow: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9.5,
    letterSpacing: 0.8,
    textTransform: 'uppercase',
    color: COLORS.goldDark,
  },
  alertTitle: {
    fontFamily: FONTS.serif,
    fontSize: 14.5,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  alertSub: { ...TYPE.caption, fontSize: 11, lineHeight: 15 },

  sectionCard: { ...CARD },
  sectionTitle: { ...TYPE.section, marginBottom: 4 },
  sectionHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
  },
  sectionMeta: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.muted },
  seeAll: { flexDirection: 'row', alignItems: 'center', gap: 4, minHeight: 36, paddingLeft: 8 },
  seeAllText: { fontFamily: FONTS.sansSemibold, fontSize: 12, color: COLORS.goldDark },
  allocationTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 4,
    overflow: 'hidden',
    marginBottom: 10,
  },
  allocFill: { height: '100%' },
  allocLegendRow: { flexDirection: 'row', justifyContent: 'space-between' },
  legendLabel: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  holdingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 11,
  },
  rowBorder: { borderBottomWidth: 1, borderBottomColor: COLORS.line },
  holdingLeft: { flex: 1, paddingRight: 8 },
  holdingTickerRow: { flexDirection: 'row', alignItems: 'center', gap: 6, marginBottom: 2 },
  holdingTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 14,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  holdingName: { fontFamily: FONTS.sans, fontSize: 11.5, color: COLORS.body },
  holdingQty: {
    fontFamily: FONTS.sans,
    fontSize: 10.5,
    color: COLORS.dim,
    marginTop: 1,
    fontVariant: ['tabular-nums'],
  },
  driftBand: { flexDirection: 'row', alignItems: 'center', gap: 2 },
  driftText: { fontFamily: FONTS.sansMedium, fontSize: 9, color: COLORS.sage },
  holdingRight: { alignItems: 'flex-end' },
  holdingValue: {
    fontFamily: FONTS.serifRegular,
    fontSize: 15,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  gainText: { fontFamily: FONTS.sansSemibold, fontSize: 10.5, color: COLORS.emerald },
  footNoteCard: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    borderRadius: RADIUS.md,
    paddingVertical: 10,
    paddingHorizontal: 14,
  },
  footNoteRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  footNote: { fontFamily: FONTS.sans, fontSize: 11, color: COLORS.body, fontVariant: ['tabular-nums'] },
  footNoteGain: { fontFamily: FONTS.sansSemibold, color: COLORS.emerald },
});
