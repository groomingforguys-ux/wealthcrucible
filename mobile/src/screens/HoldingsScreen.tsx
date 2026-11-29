import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, Alert, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { BackRow } from '../components/BackRow';
import { IconSearch } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { MOCK_HOLDINGS } from '../data/mockData';
import { fetchHoldingsFromModel } from '../lib/api';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';
import { HoldingItem } from '../types';

type BasketFilter = 'ALL' | 'SHIELD' | 'CORE' | 'EDGE';

interface HoldingsScreenProps {
  hideBalances: boolean;
  onBack: () => void;
}

export const HoldingsScreen: React.FC<HoldingsScreenProps> = ({ hideBalances, onBack }) => {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState<BasketFilter>('ALL');
  const [holdings, setHoldings] = useState<HoldingItem[]>(MOCK_HOLDINGS);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const loadHoldings = useCallback(async () => {
    setLoading(true);
    const res = await fetchHoldingsFromModel();
    setHoldings(res.holdings);
    setIsOffline(!res.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadHoldings();
  }, [loadHoldings]);

  const rows = useMemo(() => {
    const q = query.trim().toUpperCase();
    return holdings.filter((h) => {
      const matchesBasket = filter === 'ALL' || h.basket === filter;
      const matchesQuery = !q || h.ticker.includes(q) || h.name.toUpperCase().includes(q);
      return matchesBasket && matchesQuery;
    });
  }, [query, filter, holdings]);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <BackRow label="Home" onPress={onBack} />
      <View style={styles.headerRow}>
        <Text style={TYPE.display}>Holdings</Text>
        {loading ? (
          <ActivityIndicator size="small" color={COLORS.gold} />
        ) : isOffline ? (
          <PressScale onPress={loadHoldings} style={styles.offlinePill}>
            <Text style={styles.offlinePillText}>Cached · Retry</Text>
          </PressScale>
        ) : null}
      </View>
      <Text style={[TYPE.body, { marginTop: 4 }]}>
        {rows.length} scrips in your Demat. Tap a row for lot detail.
      </Text>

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
        {rows.map((h, idx) => (
          <PressScale
            key={h.ticker}
            style={[styles.row, idx !== rows.length - 1 && styles.rowBorder]}
            onPress={() =>
              Alert.alert(
                h.ticker,
                `${h.name}\n${h.shares} shares in ${h.depository}\nAvg ${hideBalances ? '••••' : formatINR(h.avgBuyPrice)} · now ${hideBalances ? '••••' : formatINR(h.currentPrice)}\nUnrealised ${hideBalances ? '••••' : `+${h.unrealizedGainPct}% (${formatINR(h.unrealizedGainINR)})`}\nBasket ${h.basket}`
              )
            }
          >
            <View style={styles.left}>
              <View style={styles.tickerRow}>
                <Text style={styles.ticker}>{h.ticker}</Text>
                <Text style={styles.tag}>{h.basket}</Text>
                <Text style={styles.dep}>{h.depository}</Text>
              </View>
              <Text style={styles.name}>{h.name}</Text>
              <Text style={styles.qty}>
                {h.shares} shares · avg {hideBalances ? '••••' : formatINR(h.avgBuyPrice)}
              </Text>
            </View>
            <View style={styles.right}>
              <Text style={styles.value}>{hideBalances ? '••••' : formatINR(h.shares * h.currentPrice)}</Text>
              <Text style={styles.gain}>{hideBalances ? '••••' : `+${h.unrealizedGainPct}%`}</Text>
            </View>
          </PressScale>
        ))}
        {rows.length === 0 && <Text style={styles.empty}>No scrips match that search.</Text>}
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.cream },
  content: { padding: SPACING.md, paddingBottom: 40 },
  headerRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  offlinePill: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADIUS.pill,
  },
  offlinePillText: { fontFamily: FONTS.sansSemibold, fontSize: 9.5, color: COLORS.goldDark },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginTop: 16,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    minHeight: 48,
  },
  search: {
    flex: 1,
    fontFamily: FONTS.sansMedium,
    fontSize: 14,
    color: COLORS.green,
    paddingVertical: 10,
  },
  chips: { flexDirection: 'row', gap: 8, marginTop: 12, marginBottom: 12 },
  chip: {
    paddingHorizontal: 12,
    minHeight: 36,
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
  tickerRow: { flexDirection: 'row', alignItems: 'center', gap: 6, marginBottom: 2 },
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
    letterSpacing: 0.4,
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
  name: { fontFamily: FONTS.sans, fontSize: 11.5, color: COLORS.body },
  qty: { fontFamily: FONTS.sans, fontSize: 11, color: COLORS.dim, marginTop: 2, fontVariant: ['tabular-nums'] },
  right: { alignItems: 'flex-end' },
  value: { fontFamily: FONTS.serifRegular, fontSize: 15, color: COLORS.green, fontVariant: ['tabular-nums'] },
  gain: { fontFamily: FONTS.sansSemibold, fontSize: 11.5, color: COLORS.emerald, fontVariant: ['tabular-nums'] },
  empty: { ...TYPE.caption, textAlign: 'center', paddingVertical: 20 },
});
