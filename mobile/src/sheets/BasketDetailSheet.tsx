import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import {
  fetchThreeBasketBacktest,
  fetchThreeBasketDetail,
  simulateBasketInvestment,
} from '../services/wealthApi';
import { TOKENS } from '../theme/tokens';
import type {
  BacktestMetricsResponse,
  InvestmentSimulationResponse,
  RiskProfile,
  ThreeBasketSummary,
} from '../types';

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString('en-IN')}`;
}

export const BasketDetailSheet: React.FC = () => {
  const { selectedBasketSlug, closeBasketDetailSheet, setActiveTab } = useWealth();
  const [preset, setPreset] = useState<RiskProfile>('BALANCED');
  const [basket, setBasket] = useState<ThreeBasketSummary | null>(null);
  const [backtest, setBacktest] = useState<BacktestMetricsResponse | null>(null);
  const [amountInput, setAmountInput] = useState('100000');
  const [sim, setSim] = useState<InvestmentSimulationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!selectedBasketSlug) return;
    let active = true;
    setLoading(true);
    setError(null);
    Promise.all([
      fetchThreeBasketDetail(selectedBasketSlug, preset),
      fetchThreeBasketBacktest(selectedBasketSlug, preset),
    ])
      .then(([b, bt]) => {
        if (!active) return;
        setBasket(b);
        setBacktest(bt);
        setAmountInput(String(Math.max(b.min_investment_inr, 100000)));
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load basket');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [selectedBasketSlug, preset]);

  useEffect(() => {
    if (!selectedBasketSlug || !basket) return;
    const amt = Number(amountInput);
    if (!Number.isFinite(amt) || amt <= 0) return;
    let active = true;
    simulateBasketInvestment(selectedBasketSlug, amt, basket.preset_weights ? preset : undefined)
      .then((res) => {
        if (active) setSim(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [selectedBasketSlug, basket, preset, amountInput]);

  return (
    <Modal visible={!!selectedBasketSlug} animationType="slide" presentationStyle="pageSheet">
      <View style={styles.container}>
        <View style={styles.topBar}>
          <Text style={styles.topTitle}>{basket?.name ?? 'Basket Details'}</Text>
          <Pressable onPress={closeBasketDetailSheet} style={styles.closeBtn}>
            <Text style={styles.closeText}>Close</Text>
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.content}>
          {loading && <ActivityIndicator size="small" color={TOKENS.colors.darkCard} />}
          {error && <Text style={styles.errorText}>{error}</Text>}

          {basket && (
            <>
              <View style={styles.metaRow}>
                <Text style={styles.badge}>{basket.regulatory_mode}</Text>
                <Text style={styles.muted}>Min {formatINR(basket.min_investment_inr)}</Text>
              </View>
              <Text style={styles.desc}>{basket.description}</Text>

              {basket.preset_weights && (
                <View style={styles.presetRow}>
                  {(['AGGRESSIVE', 'BALANCED', 'CONSERVATIVE'] as RiskProfile[]).map((p) => (
                    <Pressable
                      key={p}
                      onPress={() => setPreset(p)}
                      style={[styles.presetBtn, preset === p && styles.presetBtnActive]}
                    >
                      <Text style={[styles.presetText, preset === p && styles.presetTextActive]}>
                        {p}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              )}

              {backtest && (
                <View style={styles.metricsCard}>
                  <Text style={styles.sectionTitle}>TRI Performance ({backtest.start_date} → {backtest.end_date})</Text>
                  <View style={styles.metricsGrid}>
                    <Text style={styles.metricItem}>CAGR: {backtest.cagr_pct}%</Text>
                    <Text style={styles.metricItem}>MaxDD: {backtest.max_drawdown_pct}%</Text>
                    <Text style={styles.metricItem}>Sharpe: {backtest.sharpe_ratio}</Text>
                    <Text style={styles.metricItem}>Sortino: {backtest.sortino_ratio}</Text>
                  </View>
                </View>
              )}

              <View style={styles.simCard}>
                <Text style={styles.sectionTitle}>Live Investment Simulator</Text>
                <TextInput
                  keyboardType="numeric"
                  value={amountInput}
                  onChangeText={setAmountInput}
                  style={styles.input}
                  placeholder="Amount (INR)"
                />
                {sim && (
                  <>
                    <Text style={styles.muted}>
                      Deployed {formatINR(sim.deployed_amount_inr)} • Buffer {formatINR(sim.cash_buffer_inr)} • Max Error ±{sim.max_weight_error_pct}%
                    </Text>
                    {sim.legs.map((leg) => (
                      <View key={`${leg.sequence_order}-${leg.instrument_id}`} style={styles.legRow}>
                        <Text style={styles.legSymbol}>{leg.symbol}</Text>
                        <Text style={styles.legQty}>
                          {sim.execution_rail === 'DEMAT_EXCHANGE'
                            ? `${leg.quantity_or_amount} sh @ ₹${leg.limit_price?.toFixed(2) ?? 'MKT'}`
                            : formatINR(leg.quantity_or_amount)}
                        </Text>
                      </View>
                    ))}
                  </>
                )}
              </View>

              <Text style={styles.sectionTitle}>Constituents ({basket.active_version.constituents.length})</Text>
              {basket.active_version.constituents.map((c) => (
                <View key={c.instrument_id} style={styles.legRow}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.legSymbol}>{c.symbol}</Text>
                    <Text style={styles.muted}>{c.sleeve} · ₹{c.latest_price.toLocaleString('en-IN')}</Text>
                  </View>
                  <Text style={styles.legQty}>{(c.target_weight_bps / 100).toFixed(1)}%</Text>
                </View>
              ))}

              <Pressable
                onPress={() => {
                  closeBasketDetailSheet();
                  setActiveTab('build');
                }}
                style={styles.personalizeBtn}
              >
                <Text style={styles.personalizeBtnText}>Personalize This Basket →</Text>
              </Pressable>
            </>
          )}
        </ScrollView>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#FFFFFF' },
  topBar: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 18,
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(24,36,24,0.1)',
  },
  topTitle: { fontSize: 18, fontWeight: '700', color: TOKENS.colors.textPrimary },
  closeBtn: { paddingHorizontal: 12, paddingVertical: 6, backgroundColor: TOKENS.colors.groupedFill, borderRadius: 999 },
  closeText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.textPrimary },
  content: { padding: 20, gap: 14, paddingBottom: 60 },
  errorText: { fontSize: 13, color: '#991B1B' },
  metaRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  badge: { fontSize: 11, fontWeight: '700', color: '#065F46', backgroundColor: '#ECFDF5', paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999 },
  muted: { fontSize: 12, color: TOKENS.colors.textSecondary },
  desc: { fontSize: 13, color: TOKENS.colors.textSecondary, lineHeight: 19 },
  presetRow: { flexDirection: 'row', gap: 8 },
  presetBtn: { flex: 1, paddingVertical: 8, borderRadius: 999, borderWidth: 1, borderColor: 'rgba(24,36,24,0.16)', alignItems: 'center' },
  presetBtnActive: { backgroundColor: TOKENS.colors.darkCard, borderColor: TOKENS.colors.darkCard },
  presetText: { fontSize: 11, fontWeight: '600', color: TOKENS.colors.textPrimary },
  presetTextActive: { color: '#DFF264' },
  metricsCard: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 14, padding: 14, gap: 8 },
  metricsGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  metricItem: { fontSize: 12, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  simCard: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 14, padding: 14, gap: 10 },
  sectionTitle: { fontSize: 14, fontWeight: '700', color: TOKENS.colors.textPrimary },
  input: { backgroundColor: '#FFFFFF', borderRadius: 10, borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)', paddingHorizontal: 12, paddingVertical: 8, fontSize: 14 },
  legRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: 'rgba(24,36,24,0.06)' },
  legSymbol: { fontSize: 13, fontWeight: '600', color: TOKENS.colors.textPrimary },
  legQty: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  personalizeBtn: { marginTop: 8, backgroundColor: TOKENS.colors.darkCard, borderRadius: 999, paddingVertical: 14, alignItems: 'center' },
  personalizeBtnText: { fontSize: 13, fontWeight: '700', color: '#DFF264' },
});
