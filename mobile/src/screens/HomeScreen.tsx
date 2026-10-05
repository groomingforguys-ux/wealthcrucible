import React from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { PrimaryButton } from '../components/Buttons';
import { CompareChart } from '../components/CompareChart';
import { IconArrow, IconEye, IconEyeOff, IconLock } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { MOCK_HOLDINGS, MOCK_PERFORMANCE, MOCK_PORTFOLIO, MOCK_REBALANCE_PROPOSAL } from '../data/mockData';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';

interface HomeScreenProps {
  hideBalances: boolean;
  onToggleHide: () => void;
  onOpenRebalance: () => void;
  onOpenHoldings: () => void;
  rebalanceReady: boolean;
}

export const HomeScreen: React.FC<HomeScreenProps> = ({
  hideBalances,
  onToggleHide,
  onOpenRebalance,
  onOpenHoldings,
  rebalanceReady,
}) => {
  const preview = MOCK_HOLDINGS.slice(0, 5);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.hero}>
        <View style={styles.heroTop}>
          <Text style={styles.cardLabel}>Demat net worth</Text>
          <PressScale onPress={onToggleHide} style={styles.eyeBtn}>
            {hideBalances ? <IconEyeOff size={16} color={COLORS.muted} /> : <IconEye size={16} color={COLORS.muted} />}
          </PressScale>
        </View>

        <Text style={styles.netWorth}>{hideBalances ? '••••••••' : formatINR(MOCK_PORTFOLIO.totalValue)}</Text>

        <View style={styles.returnsRow}>
          <Text style={styles.returnLine}>
            XIRR <Text style={styles.green}>{hideBalances ? '••••' : `+${MOCK_PORTFOLIO.xirrPct}%`}</Text>
            {'  ·  '}
            Today <Text style={styles.green}>{hideBalances ? '••••' : `+${MOCK_PORTFOLIO.daysGainPct}%`}</Text>
          </Text>
        </View>

        <View style={styles.chartWrap}>
          <CompareChart series={MOCK_PERFORMANCE} hidden={hideBalances} />
        </View>

        {rebalanceReady ? (
          <PrimaryButton label="Confirm rebalance" onPress={onOpenRebalance} />
        ) : (
          <Text style={styles.idleHint}>No rebalance due. Drift is inside the Worth-It gate.</Text>
        )}

        <View style={styles.custodyRow}>
          <IconLock size={12} color={COLORS.emerald} />
          <Text style={styles.custodyText}>Direct CDSL custody · Zerodha Kite</Text>
        </View>
      </View>

      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>Allocation</Text>
        <View style={styles.allocationTrack}>
          <View style={[styles.allocFill, { width: `${MOCK_PORTFOLIO.allocation.equityPct}%`, backgroundColor: COLORS.emerald }]} />
          <View style={[styles.allocFill, { width: `${MOCK_PORTFOLIO.allocation.debtGSecPct}%`, backgroundColor: COLORS.gold }]} />
          <View style={[styles.allocFill, { width: `${MOCK_PORTFOLIO.allocation.cashSweepPct}%`, backgroundColor: COLORS.sage }]} />
        </View>
        <View style={styles.allocLegendRow}>
          <Text style={styles.legendLabel}>Equity {MOCK_PORTFOLIO.allocation.equityPct}%</Text>
          <Text style={styles.legendLabel}>G-Sec {MOCK_PORTFOLIO.allocation.debtGSecPct}%</Text>
          <Text style={styles.legendLabel}>Cash {MOCK_PORTFOLIO.allocation.cashSweepPct}%</Text>
        </View>
      </View>

      <View style={styles.sectionCard}>
        <View style={styles.sectionHeaderRow}>
          <Text style={styles.sectionTitle}>Holdings</Text>
          <PressScale onPress={onOpenHoldings} style={styles.seeAll}>
            <Text style={styles.seeAllText}>See all</Text>
            <IconArrow size={12} color={COLORS.goldDark} />
          </PressScale>
        </View>

        {preview.map((h, idx) => (
          <View key={h.ticker} style={[styles.holdingRow, idx !== preview.length - 1 && styles.rowBorder]}>
            <View style={styles.holdingLeft}>
              <Text style={styles.holdingTicker}>{h.ticker}</Text>
              <Text style={styles.holdingName}>{h.name}</Text>
            </View>
            <View style={styles.holdingRight}>
              <Text style={styles.holdingPrice}>
                {hideBalances ? '••••' : formatINR(h.shares * h.currentPrice)}
              </Text>
              <Text style={styles.gainText}>{hideBalances ? '••••' : `+${h.unrealizedGainPct}%`}</Text>
            </View>
          </View>
        ))}
      </View>

      {rebalanceReady && (
        <Text style={styles.footNote}>
          Drift {MOCK_REBALANCE_PROPOSAL.driftPct}% · net +{formatINR(MOCK_REBALANCE_PROPOSAL.netClientGain)} after STT
        </Text>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.cream },
  content: { padding: SPACING.md, gap: SPACING.md, paddingBottom: 40 },
  hero: { ...CARD, padding: SPACING.lg, gap: 10 },
  heroTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  cardLabel: { ...TYPE.label, color: COLORS.goldDark },
  eyeBtn: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center', marginRight: -8 },
  netWorth: { ...TYPE.metric, fontSize: 34 },
  returnsRow: { marginTop: -4 },
  returnLine: {
    fontFamily: FONTS.sansMedium,
    fontSize: 13,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  green: { fontFamily: FONTS.sansSemibold, color: COLORS.emerald, fontVariant: ['tabular-nums'] },
  chartWrap: { marginTop: 4, marginBottom: 4 },
  idleHint: { ...TYPE.caption, textAlign: 'center', paddingVertical: 8 },
  custodyRow: { flexDirection: 'row', alignItems: 'center', gap: 6, paddingTop: 4 },
  custodyText: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.body },
  sectionCard: { ...CARD },
  sectionTitle: { ...TYPE.section, marginBottom: 10 },
  sectionHeaderRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 },
  seeAll: { flexDirection: 'row', alignItems: 'center', gap: 4, minHeight: 44, paddingLeft: 8 },
  seeAllText: { fontFamily: FONTS.sansSemibold, fontSize: 12, color: COLORS.goldDark },
  allocationTrack: { flexDirection: 'row', height: 8, borderRadius: 4, overflow: 'hidden', marginBottom: 10 },
  allocFill: { height: '100%' },
  allocLegendRow: { flexDirection: 'row', justifyContent: 'space-between' },
  legendLabel: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.body, fontVariant: ['tabular-nums'] },
  holdingRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 12 },
  rowBorder: { borderBottomWidth: 1, borderBottomColor: COLORS.line },
  holdingLeft: { flex: 1, paddingRight: 8 },
  holdingTicker: { fontFamily: FONTS.sansSemibold, fontSize: 13.5, color: COLORS.green, fontVariant: ['tabular-nums'] },
  holdingName: { fontFamily: FONTS.sans, fontSize: 11.5, color: COLORS.body, marginTop: 1 },
  holdingRight: { alignItems: 'flex-end' },
  holdingPrice: { fontFamily: FONTS.serifRegular, fontSize: 15, color: COLORS.green, fontVariant: ['tabular-nums'] },
  gainText: { fontFamily: FONTS.sansSemibold, fontSize: 11.5, color: COLORS.emerald, fontVariant: ['tabular-nums'] },
  footNote: { fontFamily: FONTS.sans, fontSize: 11, color: COLORS.dim, textAlign: 'center', fontVariant: ['tabular-nums'] },
});
