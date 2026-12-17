import React from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import { TOKENS } from '../theme/tokens';

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString('en-IN')}`;
}

export const PortfolioScreen: React.FC = () => {
  const {
    session,
    summary,
    summaryLoading,
    summaryError,
    reloadSummary,
    setActiveTab,
    openAccountSheet,
  } = useWealth();

  if (!session) {
    return (
      <ScrollView style={styles.container} contentContainerStyle={styles.emptyWrap}>
        <Text style={styles.eyebrow}>PORTFOLIO &amp; HOLDINGS</Text>
        <Text style={styles.title}>Sign in to view your live portfolio</Text>
        <Text style={styles.muted}>
          Your holdings, target allocation drift, transition schedule, and execution orders are loaded directly from your encrypted Sikka Wealth account.
        </Text>
        <View style={styles.ctaRow}>
          <Pressable onPress={openAccountSheet} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Sign In</Text>
          </Pressable>
          <Pressable onPress={() => setActiveTab('build')} style={styles.secondaryBtn}>
            <Text style={styles.secondaryBtnText}>Run CAS X-Ray</Text>
          </Pressable>
        </View>
      </ScrollView>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <View>
          <Text style={styles.eyebrow}>PORTFOLIO · LIVE CUSTODY</Text>
          <Text style={styles.title}>{formatINR(summary?.total_value_inr ?? 0)}</Text>
        </View>
        <Pressable onPress={reloadSummary} style={styles.secondaryBtn}>
          <Text style={styles.secondaryBtnText}>Refresh</Text>
        </Pressable>
      </View>

      {summaryLoading && <ActivityIndicator size="small" color={TOKENS.colors.darkCard} />}

      {summaryError && (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{summaryError}</Text>
          <Pressable onPress={reloadSummary} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Retry</Text>
          </Pressable>
        </View>
      )}

      {!summaryLoading && summary && summary.holdings.length === 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>No holdings imported yet</Text>
          <Text style={styles.muted}>
            Upload your CAMS/KFintech/NSDL/CDSL CAS PDF to run a live X-Ray and generate your personalized basket.
          </Text>
          <View style={styles.ctaRow}>
            <Pressable onPress={() => setActiveTab('build')} style={styles.primaryBtn}>
              <Text style={styles.primaryBtnText}>Run CAS X-Ray</Text>
            </Pressable>
            <Pressable onPress={() => setActiveTab('home')} style={styles.secondaryBtn}>
              <Text style={styles.secondaryBtnText}>Explore 3 Baskets</Text>
            </Pressable>
          </View>
        </View>
      )}

      {summary && summary.holdings.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Holdings ({summary.holdings.length})</Text>
          {summary.holdings.map((h, idx) => (
            <View key={`${h.isin}-${idx}`} style={styles.row}>
              <View style={{ flex: 1 }}>
                <Text style={styles.rowTitle}>{h.symbol || h.name}</Text>
                <Text style={styles.muted}>
                  {h.isin} · {h.units} units · {h.plan_type}
                </Text>
              </View>
              <Text style={styles.rowValue}>{formatINR(h.current_value)}</Text>
            </View>
          ))}
        </View>
      )}

      {summary?.target_allocation && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>
            Active Target Allocation ({summary.target_allocation.suitability_status})
          </Text>
          <Text style={styles.muted}>
            Tracking Error: {summary.target_allocation.tracking_error_bps} bps
          </Text>
          {summary.target_allocation.target_weights.slice(0, 6).map((tw) => (
            <View key={tw.instrument_id} style={styles.row}>
              <Text style={styles.rowTitle}>{tw.symbol}</Text>
              <Text style={styles.rowValue}>{(tw.target_weight_bps / 100).toFixed(1)}%</Text>
            </View>
          ))}
        </View>
      )}

      {summary && summary.execution_orders.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Recent Orders ({summary.execution_orders.length})</Text>
          {summary.execution_orders.map((ord) => (
            <View key={ord.id} style={styles.row}>
              <View>
                <Text style={styles.rowTitle}>
                  {ord.side} · {ord.execution_rail}
                </Text>
                <Text style={styles.muted}>{ord.external_order_id || ord.id}</Text>
              </View>
              <Text style={styles.statusTag}>{ord.status}</Text>
            </View>
          ))}
        </View>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: TOKENS.colors.groupedFill },
  content: { padding: 20, paddingBottom: 110, gap: 16 },
  emptyWrap: { padding: 24, paddingTop: 64, gap: 14 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  eyebrow: { fontSize: 10, letterSpacing: 1.4, color: TOKENS.colors.textSecondary, fontWeight: '600' },
  title: { fontSize: 26, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  muted: { fontSize: 12, color: TOKENS.colors.textSecondary, lineHeight: 18 },
  ctaRow: { flexDirection: 'row', gap: 10, marginTop: 8 },
  primaryBtn: { backgroundColor: TOKENS.colors.darkCard, borderRadius: 999, paddingHorizontal: 18, paddingVertical: 10 },
  primaryBtnText: { color: '#DFF264', fontSize: 12, fontWeight: '700' },
  secondaryBtn: { backgroundColor: '#FFFFFF', borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)', borderRadius: 999, paddingHorizontal: 16, paddingVertical: 10 },
  secondaryBtnText: { color: TOKENS.colors.textPrimary, fontSize: 12, fontWeight: '600' },
  errorBox: { backgroundColor: '#FEF2F2', borderColor: '#FCA5A5', borderWidth: 1, borderRadius: 16, padding: 14, gap: 10 },
  errorText: { fontSize: 12, color: '#991B1B' },
  card: { backgroundColor: '#FFFFFF', borderRadius: 18, padding: 16, borderWidth: 1, borderColor: 'rgba(24,36,24,0.1)', gap: 10 },
  cardTitle: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: 'rgba(24,36,24,0.06)' },
  rowTitle: { fontSize: 13, fontWeight: '600', color: TOKENS.colors.textPrimary },
  rowValue: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  statusTag: { fontSize: 10, fontWeight: '700', color: '#065F46', backgroundColor: '#ECFDF5', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
});
