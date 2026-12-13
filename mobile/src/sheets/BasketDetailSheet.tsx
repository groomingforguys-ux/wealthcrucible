import React, { useEffect, useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import {
  IconArrowRight,
  IconCheck,
  MoneyText,
  NativeSheet,
  StatusPill,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import {
  type BasketPerformanceReport,
  CURATED_BASKETS,
  fetchBasketPerformance,
  fetchSikkaV1Baskets,
  mapBasketIdToPerformanceId,
  type SikkaV1BasketSummary,
} from '../services/wealthApi';
import { TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { formatINR } from '../utils/format';
import { triggerSuccessHaptic } from '../utils/haptics';

export const BasketDetailSheet: React.FC = () => {
  const {
    selectedBasketId,
    closeBasketDetailSheet,
    activeStrategy,
    setActiveStrategy,
    holdings,
  } = useWealth();

  const basket = useMemo(
    () => CURATED_BASKETS.find((b) => b.id === selectedBasketId) ?? null,
    [selectedBasketId]
  );

  const [perfReport, setPerfReport] = useState<BasketPerformanceReport | null>(null);
  const [v1Spec, setV1Spec] = useState<SikkaV1BasketSummary | null>(null);

  useEffect(() => {
    if (!selectedBasketId) {
      setPerfReport(null);
      setV1Spec(null);
      return;
    }
    let cancelled = false;
    const perfId = mapBasketIdToPerformanceId(selectedBasketId);
    void Promise.all([
      fetchBasketPerformance(perfId),
      fetchSikkaV1Baskets(),
    ]).then(([report, baskets]) => {
      if (cancelled) return;
      if (report) setPerfReport(report);
      const match = baskets.find((b) => b.id === perfId) ?? null;
      if (match) setV1Spec(match);
    });
    return () => {
      cancelled = true;
    };
  }, [selectedBasketId]);

  const constituents = useMemo(() => {
    if (!basket) return [];
    if (basket.id === 'SHIELD') {
      return holdings.filter((h) => h.sleeve !== 'Quality Equity').concat(holdings.slice(0, 3));
    }
    if (basket.id === 'EDGE') {
      return holdings.filter((h) => h.sleeve === 'Quality Equity').slice(0, 7);
    }
    return holdings.slice(0, 8);
  }, [basket, holdings]);

  if (!basket) {
    return (
      <NativeSheet
        visible={false}
        onClose={closeBasketDetailSheet}
        title=""
      >
        <View />
      </NativeSheet>
    );
  }

  const isActive = activeStrategy === basket.name;

  const handleAllocate = () => {
    triggerSuccessHaptic();
    setActiveStrategy(basket.name);
    closeBasketDetailSheet();
  };

  return (
    <NativeSheet
      visible={!!selectedBasketId}
      onClose={closeBasketDetailSheet}
      title={basket.name}
      subtitle={`${basket.riskTag} · ${basket.cadence}`}
      footer={
        <Pressable
          onPress={handleAllocate}
          style={({ pressed }) => [
            styles.ctaBtn,
            isActive && styles.ctaBtnActive,
            pressed && { opacity: 0.88 },
          ]}
        >
          {isActive && <IconCheck size={16} color={TOKENS.colors.emerald} strokeWidth={2.2} />}
          <Text style={[styles.ctaText, isActive && styles.ctaTextActive]}>
            {isActive ? `Active Mandate · ${basket.name}` : `Switch / Allocate to ${basket.name}`}
          </Text>
          {!isActive && <IconArrowRight size={16} color="#FFFFFF" strokeWidth={2} />}
        </Pressable>
      }
    >
      {/* 3-Metric Summary */}
      <View style={styles.metricsRow}>
        <View style={styles.metricTile}>
          <Text style={styles.metricLabel}>
            {perfReport ? 'Backtest CAGR' : 'Target Profile'}
          </Text>
          <Text style={[styles.metricVal, { color: TOKENS.colors.emerald }]}>
            {perfReport
              ? `${perfReport.summary_metrics.cagr_pct.toFixed(1)}%`
              : `${basket.targetProfilePct.toFixed(1)}%`}
          </Text>
        </View>
        <View style={styles.metricTile}>
          <Text style={styles.metricLabel}>
            {perfReport ? 'Sharpe / Max DD' : 'Guardrail'}
          </Text>
          <Text style={styles.metricVal} numberOfLines={1}>
            {perfReport
              ? `${perfReport.summary_metrics.sharpe.toFixed(2)} · ${perfReport.summary_metrics.max_drawdown_pct.toFixed(1)}%`
              : basket.guardrailSummary}
          </Text>
        </View>
      </View>

      {/* Sleeve Breakdown Bar */}
      <View style={styles.section}>
        <Text style={styles.eyebrow}>Asset mix</Text>
        <View style={styles.barRow}>
          <View style={[styles.barSeg, { flex: basket.allocation.equity, backgroundColor: TOKENS.colors.darkCard }]} />
          <View style={[styles.barSeg, { flex: basket.allocation.gold, backgroundColor: '#D97706' }]} />
          <View style={[styles.barSeg, { flex: basket.allocation.debt, backgroundColor: TOKENS.colors.emerald }]} />
        </View>
        <Text style={styles.allocCaption}>{basket.allocationSummary}</Text>
      </View>

      {/* Turtle-style Strategy Factsheet Table (v3 Sec 5.3 & 5.4) */}
      <View style={styles.section}>
        <Text style={styles.eyebrow}>Strategy Factsheet &amp; 1Y vs Market</Text>
        <View style={{ backgroundColor: TOKENS.colors.groupedFill, borderRadius: 12, padding: 12, gap: 8 }}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={styles.metricLabel}>Investing Style</Text>
            <Text style={styles.constTicker}>{basket.riskTag}</Text>
          </View>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={styles.metricLabel}>Focus &amp; Stocks</Text>
            <Text style={styles.constTicker}>Large &amp; Mid Cap · {constituents.length}–20 stocks</Text>
          </View>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={styles.metricLabel}>Min Investment</Text>
            <Text style={styles.constTicker}>₹1,00,000 (Whole shares)</Text>
          </View>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={styles.metricLabel}>1Y / 3Y / 5Y Return</Text>
            <Text style={[styles.constTicker, { color: TOKENS.colors.emerald }]}>
              {perfReport?.windows?.['1Y']
                ? `+${perfReport.windows['1Y'].return_pct.toFixed(1)}% · +${perfReport.windows?.['3Y']?.return_pct.toFixed(1) ?? '—'}% · +${perfReport.windows?.['5Y']?.return_pct.toFixed(1) ?? '—'}%`
                : `+${basket.targetProfilePct.toFixed(1)}% Target`}
            </Text>
          </View>
          {perfReport?.summary_metrics ? (
            <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
              <Text style={styles.metricLabel}>CAGR · Max DD · Sharpe</Text>
              <Text style={styles.constTicker}>
                {perfReport.summary_metrics.cagr_pct.toFixed(1)}% · {perfReport.summary_metrics.max_drawdown_pct.toFixed(1)}% · {perfReport.summary_metrics.sharpe.toFixed(2)} ({perfReport.summary_metrics.rebalance_count} rebals)
              </Text>
            </View>
          ) : null}
          {v1Spec ? (
            <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
              <Text style={styles.metricLabel}>Sikka V1 Cadence</Text>
              <Text style={styles.constTicker}>
                {v1Spec.rebalancing.formal_rebalance_cadence} · {v1Spec.fund_count} funds
              </Text>
            </View>
          ) : null}
        </View>
      </View>

      {perfReport?.rebalance_log && perfReport.rebalance_log.length > 0 ? (
        <View style={styles.section}>
          <Text style={styles.eyebrow}>Recent Rebalance Log</Text>
          {perfReport.rebalance_log.slice(0, 3).map((entry, idx) => (
            <View key={`${entry.date || idx}`} style={styles.ruleRow}>
              <Text style={styles.constTicker}>{entry.date || 'Scheduled'}</Text>
              <Text style={styles.ruleText}>
                {entry.reason || 'Drift / cadence check'}
                {entry.turnover_pct != null ? ` · ${entry.turnover_pct.toFixed(1)}% turnover` : ''}
              </Text>
            </View>
          ))}
        </View>
      ) : null}

      {perfReport?.methodology_note || perfReport?.disclaimer ? (
        <View style={styles.section}>
          <Text style={styles.footnote}>
            {perfReport.methodology_note || perfReport.disclaimer}
          </Text>
        </View>
      ) : null}

      {/* Rules */}
      <View style={styles.section}>
        <Text style={styles.eyebrow}>Mandate rules</Text>
        {basket.rules.map((rule) => (
          <View key={rule} style={styles.ruleRow}>
            <IconCheck size={14} color={TOKENS.colors.emerald} />
            <Text style={styles.ruleText}>{rule}</Text>
          </View>
        ))}
      </View>

      {/* Constituents (Smallcase-style transparent stock weights) */}
      <View style={styles.section}>
        <View style={styles.constHeader}>
          <Text style={styles.eyebrow}>Constituents ({constituents.length} shown)</Text>
          <StatusPill label="Direct Demat" tone="neutral" />
        </View>
        {constituents.map((item, idx) => (
          <View
            key={item.ticker}
            style={[
              styles.constRow,
              idx < constituents.length - 1 && styles.rowDivider,
            ]}
          >
            <View style={styles.constLeft}>
              <Text style={styles.constTicker}>{item.ticker}</Text>
              <Text style={styles.constName} numberOfLines={1}>
                {item.name} · {item.sleeve}
              </Text>
            </View>
            <View style={styles.constRight}>
              <Text style={styles.constWeight}>{item.targetWeightPct.toFixed(1)}%</Text>
              <MoneyText amount={item.currentPrice} style={styles.constPrice} />
            </View>
          </View>
        ))}
        <Text style={styles.footnote}>
          Whole-share quantities are compiled for {formatINR(1542800)} with zero fractional drag.
        </Text>
      </View>
    </NativeSheet>
  );
};

const styles = StyleSheet.create({
  metricsRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 18,
  },
  metricTile: {
    flex: 1,
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: 12,
    padding: 12,
    gap: 4,
  },
  metricLabel: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  metricVal: {
    fontSize: 15,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  section: {
    marginBottom: 20,
  },
  eyebrow: {
    fontSize: 11,
    fontWeight: '600',
    letterSpacing: 0.7,
    color: TOKENS.colors.textTertiary,
    marginBottom: 8,
  },
  barRow: {
    flexDirection: 'row',
    gap: 3,
    marginBottom: 8,
  },
  barSeg: {
    height: 7,
    borderRadius: 4,
  },
  allocCaption: {
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  ruleRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
    marginBottom: 8,
  },
  ruleText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 18,
    color: TOKENS.colors.textPrimary,
  },
  constHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 6,
  },
  constRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 11,
    gap: 12,
  },
  rowDivider: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  constLeft: {
    flex: 1,
    minWidth: 0,
  },
  constTicker: {
    fontSize: 13.5,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  constName: {
    marginTop: 2,
    fontSize: 11.5,
    color: TOKENS.colors.textSecondary,
  },
  constRight: {
    alignItems: 'flex-end',
  },
  constWeight: {
    fontSize: 13.5,
    fontWeight: '700',
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  constPrice: {
    marginTop: 2,
    fontSize: 11.5,
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  footnote: {
    marginTop: 10,
    fontSize: 11.5,
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  ctaBtn: {
    height: 48,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  ctaBtnActive: {
    backgroundColor: TOKENS.colors.emeraldSoft,
  },
  ctaText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  ctaTextActive: {
    color: TOKENS.colors.emerald,
  },
});
