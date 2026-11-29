import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Alert, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { IconDrift, IconLock, IconSearch } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_HOLDINGS } from '../data/mockData';
import { fetchHoldingsFromModel } from '../lib/api';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';
import { HoldingItem, PersonaliseResult } from '../types';

type BasketFilter = 'ALL' | 'SHIELD' | 'CORE' | 'EDGE';

interface HoldingsScreenProps {
  hideBalances: boolean;
  excludedTickers: string[];
  personalised: PersonaliseResult | null;
}

export const HoldingsScreen: React.FC<HoldingsScreenProps> = ({
  hideBalances,
  excludedTickers,
  personalised,
}) => {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState<BasketFilter>('ALL');
  const [holdings, setHoldings] = useState<HoldingItem[]>(MOCK_HOLDINGS);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const loadHoldings = useCallback(async () => {
    setLoading(true);
    const res = await fetchHoldingsFromModel(2500000);
    setHoldings(res.holdings);
    setIsOffline(!res.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadHoldings();
  }, [loadHoldings]);

  const activeHoldings: HoldingItem[] = useMemo(() => {
    if (personalised && personalised.equity_buys.length > 0) {
      const b = (personalised.suitability.assigned_basket as 'SHIELD' | 'CORE' | 'EDGE') || 'CORE';
      return personalised.equity_buys.map((item, idx) => ({
        ticker: item.ticker,
        name: item.name,
        shares: item.shares,
        avgBuyPrice: item.cmp_inr,
        currentPrice: item.cmp_inr,
        unrealizedGainPct: 0,
        unrealizedGainINR: 0,
        basket: b,
        depository: idx % 4 === 3 ? 'NSDL' : 'CDSL',
        driftBand: '±2.5%',
      }));
    }
    return holdings;
  }, [personalised, holdings]);

  const rows = useMemo(() => {
    const q = query.trim().toUpperCase();
    return activeHoldings.filter((h) => {
      const matchesBasket = filter === 'ALL' || h.basket === filter;
      const matchesQuery = !q || h.ticker.includes(q) || h.name.toUpperCase().includes(q);
      return matchesBasket && matchesQuery;
    });
  }, [query, filter, activeHoldings]);

  const eqPct = personalised ? personalised.allocation.equity_pct : 70;
  const debtPct = personalised ? personalised.allocation.debt_pct : 20;
  const goldPct = personalised ? personalised.allocation.gold_pct : 10;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <View style={styles.headerRow}>
        <ScreenIntro
          eyebrow="Direct Demat portfolio"
          title="Holdings & drift bands"
          sub={
            personalised
              ? `Personalised ${personalised.suitability.assigned_basket} manifest · tap allocation segments to filter.`
              : 'Model universe from /api/v1/model-portfolio · tap allocation segments to filter.'
          }
        />
        {loading ? (
          <ActivityIndicator size="small" color={COLORS.gold} />
        ) : isOffline ? (
          <PressScale onPress={loadHoldings} style={styles.offlinePill}>
            <Text style={styles.offlinePillText}>Cached · Retry</Text>
          </PressScale>
        ) : null}
      </View>

      {/* Interactive Asset Allocation Bar */}
      <View style={styles.allocCard}>
        <Text style={styles.allocHeading}>Interactive allocation filter</Text>
        <View style={styles.allocTrack}>
          <PressScale
            style={[styles.allocSeg, { flex: eqPct, backgroundColor: COLORS.emerald }]}
            onPress={() => setFilter(filter === 'CORE' ? 'ALL' : 'CORE')}
          >
            <View />
          </PressScale>
          <PressScale
            style={[styles.allocSeg, { flex: debtPct, backgroundColor: COLORS.gold }]}
            onPress={() => setFilter(filter === 'SHIELD' ? 'ALL' : 'SHIELD')}
          >
            <View />
          </PressScale>
          <PressScale
            style={[styles.allocSeg, { flex: goldPct, backgroundColor: COLORS.sage }]}
            onPress={() => setFilter(filter === 'EDGE' ? 'ALL' : 'EDGE')}
          >
            <View />
          </PressScale>
        </View>
        <View style={styles.legendRow}>
          <PressScale onPress={() => setFilter(filter === 'CORE' ? 'ALL' : 'CORE')}>
            <Text style={styles.legendText}>● Core Equity ({eqPct}%)</Text>
          </PressScale>
          <PressScale onPress={() => setFilter(filter === 'SHIELD' ? 'ALL' : 'SHIELD')}>
            <Text style={styles.legendText}>● Shield / Debt ({debtPct}%)</Text>
          </PressScale>
          <PressScale onPress={() => setFilter(filter === 'EDGE' ? 'ALL' : 'EDGE')}>
            <Text style={styles.legendText}>● Edge / Gold ({goldPct}%)</Text>
          </PressScale>
        </View>
      </View>

      {/* ESOP / Stock Lockout Indicators */}
      {excludedTickers.length > 0 && (
        <View style={styles.lockoutBanner}>
          <IconLock size={12} color={COLORS.goldDark} />
          <Text style={styles.lockoutText}>
            ESOP / Lockout active: {excludedTickers.join(', ')} excluded from solver
          </Text>
        </View>
      )}

      <View style={styles.searchWrap}>
        <IconSearch size={15} color={COLORS.dim} />
        <TextInput
          style={styles.search}
          placeholder="Search ticker or name"
          placeholderTextColor={COLORS.dim}
          value={query}
          onChangeText={setQuery}
          autoCapitalize="characters"
        />
      </View>

      <View style={styles.chips}>
        {(['ALL', 'SHIELD', 'CORE', 'EDGE'] as BasketFilter[]).map((id) => (
          <PressScale key={id} style={[styles.chip, filter === id && styles.chipOn]} onPress={() => setFilter(id)}>
            <Text style={[styles.chipText, filter === id && styles.chipTextOn]}>{id === 'ALL' ? 'All' : id}</Text>
          </PressScale>
        ))}
      </View>

      <View style={styles.list}>
        {rows.map((h, idx) => {
          const isLocked = excludedTickers.includes(h.ticker);
          return (
            <PressScale
              key={h.ticker}
              style={[styles.row, idx !== rows.length - 1 && styles.rowBorder]}
              onPress={() =>
                Alert.alert(
                  h.ticker,
                  `${h.name}\n${h.shares} shares in ${h.depository}\nCMP ${hideBalances ? '••••' : formatINR(h.currentPrice)}\nDrift band ${h.driftBand ?? '±2.5%'}\nBasket ${h.basket}`
                )
              }
            >
              <View style={styles.left}>
                <View style={styles.tickerRow}>
                  <Text style={styles.ticker}>{h.ticker}</Text>
                  <Text style={styles.tag}>{h.basket}</Text>
                  <Text style={styles.dep}>{h.depository}</Text>
                  <View style={styles.driftBadge}>
                    <IconDrift size={8} color={COLORS.sage} />
                    <Text style={styles.driftText}>{h.driftBand ?? '±2.5%'}</Text>
                  </View>
                  {isLocked && (
                    <View style={styles.lockedBadge}>
                      <IconLock size={8} color={COLORS.goldDark} />
                      <Text style={styles.lockedText}>LOCKED</Text>
                    </View>
                  )}
                </View>
                <Text style={styles.name}>{h.name}</Text>
                <Text style={styles.qty}>
                  {h.shares} shares · avg {hideBalances ? '••••' : formatINR(h.avgBuyPrice)}
                </Text>
              </View>
              <View style={styles.right}>
                <Text style={styles.value}>{hideBalances ? '••••' : formatINR(h.shares * h.currentPrice)}</Text>
                <Text style={styles.gain}>
                  {hideBalances ? '••••' : h.unrealizedGainPct > 0 ? `+${h.unrealizedGainPct}%` : 'Target'}
                </Text>
              </View>
            </PressScale>
          );
        })}
        {rows.length === 0 && <Text style={styles.empty}>No scrips match that filter.</Text>}
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.cream },
  content: { padding: SPACING.md, gap: 12, paddingBottom: 40 },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 },
  offlinePill: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADIUS.pill,
  },
  offlinePillText: { fontFamily: FONTS.sansSemibold, fontSize: 9.5, color: COLORS.goldDark },
  allocCard: { ...CARD, padding: 14, gap: 8 },
  allocHeading: { ...TYPE.label, color: COLORS.goldDark },
  allocTrack: { flexDirection: 'row', height: 10, borderRadius: 5, overflow: 'hidden', gap: 2 },
  allocSeg: { height: '100%' },
  legendRow: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', gap: 6 },
  legendText: { fontFamily: FONTS.sansMedium, fontSize: 10.5, color: COLORS.body, fontVariant: ['tabular-nums'] },
  lockoutBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  lockoutText: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.goldDark, flex: 1 },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    minHeight: 46,
  },
  search: { flex: 1, fontFamily: FONTS.sansMedium, fontSize: 14, color: COLORS.green, paddingVertical: 8 },
  chips: { flexDirection: 'row', gap: 8 },
  chip: {
    paddingHorizontal: 12,
    minHeight: 34,
    justifyContent: 'center',
    borderRadius: RADIUS.pill,
    borderWidth: 1,
    borderColor: COLORS.line,
    backgroundColor: COLORS.surface,
  },
  chipOn: { backgroundColor: COLORS.green, borderColor: COLORS.green },
  chipText: { fontFamily: FONTS.sansSemibold, fontSize: 11, color: COLORS.body },
  chipTextOn: { color: COLORS.inverse },
  list: { ...CARD, paddingVertical: 4 },
  row: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 12, paddingHorizontal: 4 },
  rowBorder: { borderBottomWidth: 1, borderBottomColor: COLORS.line },
  left: { flex: 1, paddingRight: 8 },
  tickerRow: { flexDirection: 'row', alignItems: 'center', gap: 5, marginBottom: 2, flexWrap: 'wrap' },
  ticker: { fontFamily: FONTS.sansSemibold, fontSize: 14, color: COLORS.green, fontVariant: ['tabular-nums'] },
  tag: {
    fontFamily: FONTS.sansBold,
    fontSize: 8.5,
    color: COLORS.emerald,
    backgroundColor: COLORS.emeraldSoft,
    paddingHorizontal: 5,
    paddingVertical: 1,
    borderRadius: 3,
    overflow: 'hidden',
  },
  dep: {
    fontFamily: FONTS.sansBold,
    fontSize: 8.5,
    color: COLORS.goldDark,
    backgroundColor: COLORS.goldTint,
    paddingHorizontal: 5,
    paddingVertical: 1,
    borderRadius: 3,
    overflow: 'hidden',
  },
  driftBadge: { flexDirection: 'row', alignItems: 'center', gap: 2 },
  driftText: { fontFamily: FONTS.sansMedium, fontSize: 9, color: COLORS.sage, fontVariant: ['tabular-nums'] },
  lockedBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 2,
    backgroundColor: COLORS.goldTint,
    paddingHorizontal: 4,
    paddingVertical: 1,
    borderRadius: 3,
  },
  lockedText: { fontFamily: FONTS.sansBold, fontSize: 8, color: COLORS.goldDark },
  name: { fontFamily: FONTS.sans, fontSize: 11.5, color: COLORS.body },
  qty: { fontFamily: FONTS.sans, fontSize: 11, color: COLORS.dim, marginTop: 2, fontVariant: ['tabular-nums'] },
  right: { alignItems: 'flex-end' },
  value: { fontFamily: FONTS.serifRegular, fontSize: 15, color: COLORS.green, fontVariant: ['tabular-nums'] },
  gain: { fontFamily: FONTS.sansSemibold, fontSize: 11, color: COLORS.emerald, fontVariant: ['tabular-nums'] },
  empty: { ...TYPE.caption, textAlign: 'center', paddingVertical: 20 },
});
