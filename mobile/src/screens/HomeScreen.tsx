import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import { fetchThreeBasketBacktest } from '../services/wealthApi';
import { TOKENS } from '../theme/tokens';
import type { BacktestMetricsResponse } from '../types';

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString('en-IN')}`;
}

export const HomeScreen: React.FC = () => {
  const {
    baskets,
    basketsLoading,
    basketsError,
    reloadBaskets,
    openBasketDetailSheet,
    openAccountSheet,
    setActiveTab,
    session,
  } = useWealth();

  const [backtests, setBacktests] = useState<Record<string, BacktestMetricsResponse>>({});

  useEffect(() => {
    if (!baskets.length) return;
    let active = true;
    Promise.all(
      baskets.map((b) =>
        fetchThreeBasketBacktest(b.slug)
          .then((res) => [b.slug, res] as const)
          .catch(() => null)
      )
    ).then((results) => {
      if (!active) return;
      const next: Record<string, BacktestMetricsResponse> = {};
      for (const r of results) {
        if (r) next[r[0]] = r[1];
      }
      setBacktests(next);
    });
    return () => {
      active = false;
    };
  }, [baskets]);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <View>
          <Text style={styles.eyebrow}>SIKKA WEALTH · 3-BASKET ENGINE</Text>
          <Text style={styles.title}>Curated &amp; Personalized</Text>
        </View>
        <Pressable onPress={openAccountSheet} style={styles.accountPill}>
          <Text style={styles.accountPillText}>
            {session ? session.email.split('@')[0] : 'Sign In / Custody'}
          </Text>
        </Pressable>
      </View>

      <View style={styles.ctaBanner}>
        <Text style={styles.ctaTitle}>Run a Live CAS Portfolio X-Ray</Text>
        <Text style={styles.ctaBody}>
          Upload your CAMS/KFintech/NSDL/CDSL CAS PDF to uncover hidden Regular-plan TER drag and get a tax-aware transition plan.
        </Text>
        <Pressable onPress={() => setActiveTab('build')} style={styles.ctaBtn}>
          <Text style={styles.ctaBtnText}>Start Personalization →</Text>
        </Pressable>
      </View>

      {basketsLoading && (
        <View style={styles.centerBox}>
          <ActivityIndicator size="small" color={TOKENS.colors.darkCard} />
          <Text style={styles.muted}>Loading live 3-Basket catalog...</Text>
        </View>
      )}

      {!basketsLoading && basketsError && (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{basketsError}</Text>
          <Pressable onPress={reloadBaskets} style={styles.retryBtn}>
            <Text style={styles.retryText}>Retry</Text>
          </Pressable>
        </View>
      )}

      {!basketsLoading && !basketsError && baskets.length === 0 && (
        <View style={styles.centerBox}>
          <Text style={styles.muted}>No active baskets available.</Text>
        </View>
      )}

      {!basketsLoading &&
        !basketsError &&
        baskets.map((basket) => {
          const bt = backtests[basket.slug];
          return (
            <Pressable
              key={basket.id}
              onPress={() => openBasketDetailSheet(basket.slug)}
              style={styles.card}
            >
              <View style={styles.cardTop}>
                <Text style={styles.badge}>{basket.regulatory_mode}</Text>
                <Text style={styles.railTag}>
                  {basket.execution_rail === 'DEMAT_EXCHANGE' ? 'NSE Demat' : 'RTA / AMFI'}
                </Text>
              </View>
              <Text style={styles.cardTitle}>{basket.name}</Text>
              <Text style={styles.cardDesc}>{basket.description}</Text>

              <View style={styles.metricsRow}>
                <View style={styles.metricCell}>
                  <Text style={styles.metricLabel}>Min Ticket</Text>
                  <Text style={styles.metricValue}>{formatINR(basket.min_investment_inr)}</Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.metricLabel}>TRI CAGR</Text>
                  <Text style={styles.metricValue}>{bt ? `${bt.cagr_pct}%` : '—'}</Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.metricLabel}>Max DD</Text>
                  <Text style={styles.metricValue}>{bt ? `${bt.max_drawdown_pct}%` : '—'}</Text>
                </View>
                <View style={styles.metricCell}>
                  <Text style={styles.metricLabel}>Sharpe</Text>
                  <Text style={styles.metricValue}>{bt ? String(bt.sharpe_ratio) : '—'}</Text>
                </View>
              </View>
            </Pressable>
          );
        })}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: TOKENS.colors.groupedFill },
  content: { padding: 20, paddingBottom: 110, gap: 16 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  eyebrow: { fontSize: 10, letterSpacing: 1.5, color: TOKENS.colors.textSecondary, fontWeight: '600' },
  title: { fontSize: 24, fontWeight: '700', color: TOKENS.colors.textPrimary, marginTop: 2 },
  accountPill: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: 'rgba(24,36,24,0.14)',
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  accountPillText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.textPrimary },
  ctaBanner: {
    backgroundColor: TOKENS.colors.darkCard,
    borderRadius: 20,
    padding: 18,
    gap: 8,
  },
  ctaTitle: { fontSize: 16, fontWeight: '700', color: '#F5FCEB' },
  ctaBody: { fontSize: 12, color: '#D4DAD2', lineHeight: 18 },
  ctaBtn: {
    alignSelf: 'flex-start',
    marginTop: 4,
    backgroundColor: '#DFF264',
    borderRadius: 999,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  ctaBtnText: { fontSize: 12, fontWeight: '700', color: '#182418' },
  centerBox: { padding: 28, alignItems: 'center', gap: 8 },
  muted: { fontSize: 13, color: TOKENS.colors.textSecondary },
  errorBox: {
    backgroundColor: '#FEF2F2',
    borderColor: '#FCA5A5',
    borderWidth: 1,
    borderRadius: 16,
    padding: 16,
    gap: 10,
  },
  errorText: { fontSize: 13, color: '#991B1B' },
  retryBtn: {
    alignSelf: 'flex-start',
    backgroundColor: '#182418',
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 6,
  },
  retryText: { fontSize: 12, color: '#FFFFFF', fontWeight: '600' },
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 20,
    padding: 18,
    borderWidth: 1,
    borderColor: 'rgba(24,36,24,0.1)',
    gap: 10,
  },
  cardTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  badge: {
    fontSize: 10,
    fontWeight: '700',
    color: '#065F46',
    backgroundColor: '#ECFDF5',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  railTag: { fontSize: 11, color: TOKENS.colors.textSecondary, fontWeight: '600' },
  cardTitle: { fontSize: 18, fontWeight: '700', color: TOKENS.colors.textPrimary },
  cardDesc: { fontSize: 12, color: TOKENS.colors.textSecondary, lineHeight: 18 },
  metricsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: 12,
    padding: 12,
  },
  metricCell: { gap: 2 },
  metricLabel: { fontSize: 10, color: TOKENS.colors.textSecondary },
  metricValue: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
});
