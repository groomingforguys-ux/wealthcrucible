import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { IconArrow, IconCommittee, IconDiamond, IconLock, IconShield, IconSparkle, IconTriangle } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_BASKETS } from '../data/mockData';
import { fetchBacktestData } from '../lib/api';
import { CARD, COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE } from '../theme';
import { MandateBasket } from '../types';

interface MandatesScreenProps {
  onOpenDiscovery: () => void;
  onOpenCommittee: () => void;
}

const BASKET_ICON = {
  SHIELD: IconShield,
  CORE: IconDiamond,
  EDGE: IconTriangle,
} as const;

export const MandatesScreen: React.FC<MandatesScreenProps> = ({ onOpenDiscovery, onOpenCommittee }) => {
  const [selectedBasket, setSelectedBasket] = useState<'SHIELD' | 'CORE' | 'EDGE'>('CORE');
  const [baskets, setBaskets] = useState<MandateBasket[]>(MOCK_BASKETS);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);
  const [excludedStocks, setExcludedStocks] = useState<string[]>(['INFY', 'WIPRO']);
  const [newStockInput, setNewStockInput] = useState('');

  const loadBaskets = useCallback(async () => {
    setLoading(true);
    const res = await fetchBacktestData();
    setBaskets(res.baskets);
    setIsOffline(!res.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadBaskets();
  }, [loadBaskets]);

  const addExclusion = () => {
    const clean = newStockInput.trim().toUpperCase();
    if (clean && !excludedStocks.includes(clean)) {
      setExcludedStocks([...excludedStocks, clean]);
      setNewStockInput('');
    }
  };

  const removeExclusion = (ticker: string) => {
    setExcludedStocks(excludedStocks.filter((s) => s !== ticker));
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer} showsVerticalScrollIndicator={false}>
      <ScreenIntro
        eyebrow="SEBI RA quantitative baskets"
        title="Quantitative mandate engine"
        sub="Disciplined multi-factor weights executed directly in your personal Demat. No mutual fund lock-in."
      />

      {loading && (
        <View style={styles.statusBanner}>
          <ActivityIndicator size="small" color={COLORS.gold} />
          <Text style={styles.statusText}>Syncing 5-year PIT backtests…</Text>
        </View>
      )}
      {!loading && isOffline && (
        <PressScale style={styles.statusBanner} onPress={loadBaskets}>
          <Text style={styles.statusText}>Showing cached backtests · Tap to retry</Text>
        </PressScale>
      )}

      <View style={styles.basketsList}>
        {baskets.map((basket) => {
          const isSelected = selectedBasket === basket.id;
          const Icon = BASKET_ICON[basket.id];

          return (
            <PressScale
              key={basket.id}
              style={[styles.basketCard, isSelected && styles.basketCardActive]}
              onPress={() => setSelectedBasket(basket.id)}
            >
              <View style={styles.basketTopRow}>
                <View style={styles.basketNameBadgeRow}>
                  <Icon size={14} color={isSelected ? COLORS.gold : COLORS.sage} />
                  <Text style={styles.basketName}>{basket.name}</Text>
                  {isSelected && (
                    <View style={styles.activePill}>
                      <Text style={styles.activePillText}>Active</Text>
                    </View>
                  )}
                </View>
                <Text style={styles.cadenceText}>{basket.rebalanceCadence}</Text>
              </View>

              <Text style={styles.basketTagline}>{basket.tagline}</Text>

              <View style={styles.metricsRow}>
                <View style={styles.metricItem}>
                  <Text style={styles.metricVal}>+{basket.fiveYearCAGR}%</Text>
                  <Text style={styles.metricLabel}>5Y CAGR</Text>
                </View>
                <View style={styles.metricItem}>
                  <Text style={styles.metricVal}>{basket.sharpe}</Text>
                  <Text style={styles.metricLabel}>Sharpe</Text>
                </View>
                <View style={styles.metricItem}>
                  <Text style={[styles.metricVal, { color: COLORS.emerald }]}>{basket.maxDrawdown}%</Text>
                  <Text style={styles.metricLabel}>Max DD</Text>
                </View>
                <View style={styles.metricItem}>
                  <Text style={[styles.metricVal, { color: COLORS.goldDark }]}>+{basket.alphaVsNifty}%</Text>
                  <Text style={styles.metricLabel}>Alpha vs TRI</Text>
                </View>
              </View>

              <Text style={styles.allocText}>
                Large-cap {basket.targetAllocation.largeCap}% · Mid-cap {basket.targetAllocation.midCap}% · Cash{' '}
                {basket.targetAllocation.cashSweep}%
              </Text>
            </PressScale>
          );
        })}
      </View>

      <PressScale style={styles.committeeCard} onPress={onOpenCommittee}>
        <View style={styles.aiIntakeIconRow}>
          <IconCommittee size={16} color={COLORS.gold} />
          <Text style={styles.aiIntakeTitle}>How the engine defends you</Text>
        </View>
        <Text style={styles.aiIntakeDesc}>
          Stress tests and the six-mandate committee sit behind this door—not on the tab bar.
        </Text>
        <View style={styles.rebActionRow}>
          <Text style={styles.committeeLink}>Open committee</Text>
          <IconArrow size={13} color={COLORS.goldDark} />
        </View>
      </PressScale>

      <View style={styles.aiIntakeCard}>
        <View style={styles.aiIntakeIconRow}>
          <IconSparkle size={12} color={COLORS.goldDark} />
          <Text style={styles.aiIntakeTitle}>Switch between volatility damping and momentum?</Text>
        </View>
        <Text style={styles.aiIntakeDesc}>
          Sikka Wealth does not use manual toggles. Our AI assesses your cash-flow horizon and drawdown tolerance conversationally to
          ensure SEBI suitability.
        </Text>
        <PressScale style={styles.aiIntakeBtn} onPress={onOpenDiscovery}>
          <Text style={styles.aiIntakeBtnText}>Review mandate via AI intake</Text>
          <IconArrow size={13} color={COLORS.goldDark} />
        </PressScale>
      </View>

      <View style={styles.lockoutCard}>
        <Text style={styles.lockoutBadge}>Concentration protection</Text>
        <Text style={styles.lockoutTitle}>Single-stock & ESOP lockout</Text>
        <Text style={styles.lockoutSub}>
          Hold heavy company stock or startup ESOPs? Our quadratic knapsack solver locks out company shares and redistributes
          factor weights to non-correlated sectors.
        </Text>

        <View style={styles.chipsWrap}>
          {excludedStocks.map((ticker) => (
            <View key={ticker} style={styles.stockChip}>
              <IconLock size={11} color={COLORS.goldDark} />
              <Text style={styles.stockChipText}>{ticker}</Text>
              <PressScale onPress={() => removeExclusion(ticker)} style={styles.removeHit}>
                <Text style={styles.removeChipText}>×</Text>
              </PressScale>
            </View>
          ))}
        </View>

        <View style={styles.inputRow}>
          <TextInput
            style={styles.textInput}
            placeholder="Add ticker (e.g. RELIANCE)"
            placeholderTextColor={COLORS.dim}
            value={newStockInput}
            onChangeText={setNewStockInput}
            autoCapitalize="characters"
          />
          <PressScale style={styles.addBtn} onPress={addExclusion}>
            <Text style={styles.addBtnText}>Lock</Text>
          </PressScale>
        </View>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.cream,
  },
  contentContainer: {
    padding: SPACING.md,
    gap: SPACING.md,
    paddingBottom: 40,
  },
  statusBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  statusText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11.5,
    color: COLORS.goldDark,
  },
  basketsList: {
    gap: 12,
  },
  basketCard: {
    ...CARD,
  },
  basketCardActive: {
    borderColor: COLORS.gold,
    backgroundColor: COLORS.surface,
    borderWidth: 1.5,
  },
  basketTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  basketNameBadgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    flex: 1,
  },
  basketName: {
    fontFamily: FONTS.serif,
    fontSize: 18,
    color: COLORS.green,
  },
  activePill: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingVertical: 2,
    paddingHorizontal: 7,
    borderRadius: RADIUS.pill,
  },
  activePillText: {
    fontFamily: FONTS.sansBold,
    fontSize: 8.5,
    color: COLORS.gold,
    letterSpacing: 0.6,
    textTransform: 'uppercase',
  },
  cadenceText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 11,
    color: COLORS.dim,
  },
  basketTagline: {
    ...TYPE.caption,
    marginBottom: 12,
  },
  metricsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: COLORS.surfaceSoft,
    paddingVertical: 10,
    paddingHorizontal: 10,
    borderRadius: RADIUS.sm,
    marginBottom: 10,
  },
  metricItem: {
    alignItems: 'center',
  },
  metricVal: {
    ...TYPE.metricSm,
    fontSize: 15,
    marginBottom: 2,
  },
  metricLabel: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9,
    color: COLORS.dim,
    letterSpacing: 0.6,
    textTransform: 'uppercase',
  },
  allocText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10.5,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  committeeCard: {
    ...CARD,
  },
  committeeLink: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 12.5,
    color: COLORS.goldDark,
  },
  rebActionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  aiIntakeCard: {
    ...CARD,
    borderColor: COLORS.goldBorder,
  },
  aiIntakeIconRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 6,
  },
  aiIntakeTitle: {
    fontFamily: FONTS.serif,
    fontSize: 15,
    color: COLORS.green,
    flex: 1,
  },
  aiIntakeDesc: {
    ...TYPE.body,
    fontSize: 12.5,
    marginBottom: 14,
  },
  aiIntakeBtn: {
    ...PILL_BTN,
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingVertical: 10,
  },
  aiIntakeBtnText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 12,
    color: COLORS.goldDark,
  },
  lockoutCard: {
    ...CARD,
  },
  lockoutBadge: {
    ...TYPE.eyebrow,
    color: COLORS.goldDark,
    marginBottom: 4,
  },
  lockoutTitle: {
    ...TYPE.title,
    marginBottom: 6,
  },
  lockoutSub: {
    ...TYPE.body,
    fontSize: 12.5,
  },
  chipsWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginVertical: 12,
  },
  stockChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingVertical: 5,
    paddingHorizontal: 10,
    borderRadius: RADIUS.pill,
  },
  stockChipText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 11.5,
    color: COLORS.goldDark,
    letterSpacing: 0.4,
  },
  removeHit: {
    paddingHorizontal: 2,
  },
  removeChipText: {
    fontFamily: FONTS.sans,
    fontSize: 15,
    color: COLORS.goldDark,
    lineHeight: 16,
  },
  inputRow: {
    flexDirection: 'row',
    gap: 8,
    marginTop: 4,
  },
  textInput: {
    flex: 1,
    height: 42,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    fontFamily: FONTS.sansMedium,
    fontSize: 13,
    color: COLORS.green,
  },
  addBtn: {
    backgroundColor: COLORS.green,
    paddingHorizontal: 18,
    justifyContent: 'center',
    borderRadius: RADIUS.pill,
  },
  addBtnText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 12,
    color: COLORS.inverse,
  },
});
