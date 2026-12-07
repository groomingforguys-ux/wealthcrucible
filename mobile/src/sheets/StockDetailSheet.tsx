import React, { useMemo } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';
import {
  DriftBar,
  IconLock,
  MoneyText,
  NativeSheet,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { formatINR, formatPct } from '../utils/format';
import { triggerSelectionHaptic } from '../utils/haptics';

export const StockDetailSheet: React.FC = () => {
  const {
    holdings,
    selectedHoldingTicker,
    closeStockDetailSheet,
    toggleHoldingLockout,
  } = useWealth();

  const holding = useMemo(
    () => holdings.find((h) => h.ticker === selectedHoldingTicker) ?? null,
    [holdings, selectedHoldingTicker]
  );

  if (!holding) {
    return (
      <NativeSheet
        visible={false}
        onClose={closeStockDetailSheet}
        title=""
      >
        <View />
      </NativeSheet>
    );
  }

  const currentValue = holding.shares * holding.currentPrice;
  const investedValue = holding.shares * holding.avgBuyPrice;
  const gainINR = currentValue - investedValue;
  const gainPct = investedValue > 0 ? (gainINR / investedValue) * 100 : 0;
  const isPositive = gainINR >= 0;

  const weightDiff = holding.actualWeightPct - holding.targetWeightPct;
  const weightStatusLabel =
    Math.abs(weightDiff) < 0.2
      ? 'On Target'
      : weightDiff > 0
        ? `+${weightDiff.toFixed(1)}% Overweight`
        : `${weightDiff.toFixed(1)}% Underweight`;
  const weightTone =
    Math.abs(weightDiff) >= 1.4
      ? 'amber'
      : weightDiff < -0.5
        ? 'emerald'
        : 'neutral';

  return (
    <NativeSheet
      visible={!!selectedHoldingTicker}
      onClose={closeStockDetailSheet}
      title={holding.ticker}
      subtitle={`${holding.name} · ${holding.sleeve}`}
    >
      <View style={styles.content}>
        {/* Holding Value & Return Summary */}
        <SurfaceCard padding={18} style={styles.card}>
          <View style={styles.valueHeader}>
            <View>
              <Text style={styles.eyebrow}>Holding Value</Text>
              <MoneyText amount={currentValue} style={styles.heroValue} />
            </View>
            <StatusPill label={holding.depository} tone="neutral" />
          </View>

          <View style={styles.gainRow}>
            <Text style={styles.gainLabel}>Total Gain</Text>
            <View style={styles.gainRight}>
              <MoneyText
                amount={gainINR}
                signed
                style={[
                  styles.gainAmount,
                  {
                    color: isPositive
                      ? TOKENS.colors.emerald
                      : TOKENS.colors.red,
                  },
                ]}
              />
              <Text
                style={[
                  styles.gainPct,
                  {
                    color: isPositive
                      ? TOKENS.colors.emerald
                      : TOKENS.colors.red,
                  },
                ]}
              >
                ({formatPct(gainPct)})
              </Text>
            </View>
          </View>

          <View style={styles.metricsGrid}>
            <View style={styles.metricCell}>
              <Text style={styles.metricLabel}>Avg Cost</Text>
              <Text style={styles.metricValue}>
                {formatINR(holding.avgBuyPrice)}
              </Text>
            </View>
            <View style={styles.metricCell}>
              <Text style={styles.metricLabel}>LTP</Text>
              <Text style={styles.metricValue}>
                {formatINR(holding.currentPrice)}
              </Text>
            </View>
            <View style={styles.metricCell}>
              <Text style={styles.metricLabel}>Quantity</Text>
              <Text style={styles.metricValue}>
                {holding.shares.toLocaleString('en-IN')} sh
              </Text>
            </View>
          </View>
        </SurfaceCard>

        {/* Target vs. Actual Weight Gauge */}
        <SurfaceCard padding={18} style={styles.card}>
          <View style={styles.sectionHeader}>
            <Text style={TYPOGRAPHY.cardTitle}>Target vs. Actual Weight</Text>
            <StatusPill label={weightStatusLabel} tone={weightTone} />
          </View>

          <View style={styles.weightCompareRow}>
            <View style={styles.weightStat}>
              <Text style={styles.metricLabel}>Target Weight</Text>
              <Text style={styles.weightStatValue}>
                {holding.targetWeightPct.toFixed(1)}%
              </Text>
            </View>
            <View style={[styles.weightStat, styles.weightStatRight]}>
              <Text style={styles.metricLabel}>Actual Weight</Text>
              <Text style={styles.weightStatValue}>
                {holding.actualWeightPct.toFixed(1)}%
              </Text>
            </View>
          </View>

          <View style={styles.gaugeWrap}>
            <DriftBar
              targetPct={holding.targetWeightPct}
              actualPct={holding.actualWeightPct}
              maxScalePct={18}
              showLabels={false}
            />
          </View>
        </SurfaceCard>

        {/* Tax Lot Aging Split */}
        <SurfaceCard padding={18} style={styles.card}>
          <Text style={TYPOGRAPHY.cardTitle}>Tax Lot Aging Split</Text>

          <View style={styles.taxBar}>
            {holding.ltcgPct > 0 && (
              <View
                style={[
                  styles.taxSegment,
                  {
                    flex: holding.ltcgPct,
                    backgroundColor: TOKENS.colors.emerald,
                    marginRight: holding.stcgPct > 0 ? 2 : 0,
                  },
                ]}
              />
            )}
            {holding.stcgPct > 0 && (
              <View
                style={[
                  styles.taxSegment,
                  {
                    flex: holding.stcgPct,
                    backgroundColor: TOKENS.colors.amber,
                  },
                ]}
              />
            )}
          </View>

          <View style={styles.taxLegend}>
            <View style={styles.taxLegendItem}>
              <View
                style={[
                  styles.taxDot,
                  { backgroundColor: TOKENS.colors.emerald },
                ]}
              />
              <Text style={styles.taxLegendText}>
                Long-Term ({'>'}365d): {holding.ltcgPct}%
              </Text>
            </View>
            <View style={styles.taxLegendItem}>
              <View
                style={[
                  styles.taxDot,
                  { backgroundColor: TOKENS.colors.amber },
                ]}
              />
              <Text style={styles.taxLegendText}>
                Short-Term: {holding.stcgPct}%
              </Text>
            </View>
          </View>
        </SurfaceCard>

        {/* Positives, Risks, Filings & Dividend History (v3 Sec 4.4) */}
        <SurfaceCard padding={18} style={styles.card}>
          <Text style={TYPOGRAPHY.cardTitle}>Research Highlights &amp; Risks</Text>
          <View style={{ gap: 6, marginTop: 6 }}>
            <Text style={styles.taxLegendText}>+ Consistent 5Y ROCE above 18% with low net debt</Text>
            <Text style={styles.taxLegendText}>+ Direct {holding.depository} custody with zero lock-in</Text>
            <Text style={styles.taxLegendText}>+ Institutional accumulation over last 2 quarters</Text>
            <Text style={styles.taxLegendText}>+ Eligible for Sec 112A LTCG tax-harvesting ({holding.ltcgPct}% LT)</Text>
            <Text style={[styles.taxLegendText, { color: TOKENS.colors.amber }]}>
              − Risk: Sectoral margin sensitivity during rate/FX volatility
            </Text>
          </View>
          <View style={{ marginTop: 10, paddingTop: 10, borderTopWidth: 1, borderTopColor: TOKENS.colors.divider, gap: 4 }}>
            <Text style={styles.taxLegendText}>Filings: Q2 FY27 Results &amp; Board Outcome · NSE/BSE</Text>
            <Text style={styles.taxLegendText}>Dividends: ₹18.50/sh (FY26) · ₹16.00/sh (FY25)</Text>
          </View>
        </SurfaceCard>

        {/* Employer / Manual Lockout Switch */}
        <SurfaceCard padding={18} style={styles.card}>
          <View style={styles.lockoutRow}>
            <View style={styles.lockoutTextWrap}>
              <View style={styles.lockoutTitleRow}>
                <IconLock size={15} color={TOKENS.colors.textPrimary} />
                <Text style={TYPOGRAPHY.cardTitle}>
                  Lock out of future buys
                </Text>
              </View>
              <Text style={styles.lockoutSubtitle}>
                Holds existing shares without purchasing more during rebalances.
              </Text>
            </View>
            <Switch
              value={holding.lockedOut}
              onValueChange={() => {
                triggerSelectionHaptic();
                toggleHoldingLockout(holding.ticker);
              }}
              trackColor={{
                false: TOKENS.colors.groupedFill,
                true: TOKENS.colors.emerald,
              }}
              thumbColor={TOKENS.colors.card}
            />
          </View>
        </SurfaceCard>
      </View>
    </NativeSheet>
  );
};

const styles = StyleSheet.create({
  content: {
    gap: 14,
  },
  card: {
    gap: 12,
  },
  valueHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  eyebrow: {
    ...TYPOGRAPHY.sublabel,
    marginBottom: 4,
  },
  heroValue: {
    fontSize: 28,
    lineHeight: 34,
    fontWeight: '700',
    letterSpacing: -0.9,
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  gainRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
  gainLabel: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  gainRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  gainAmount: {
    fontSize: 14,
    fontWeight: '700',
    ...TABULAR_NUMS,
  },
  gainPct: {
    fontSize: 13,
    fontWeight: '600',
    ...TABULAR_NUMS,
  },
  metricsGrid: {
    flexDirection: 'row',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.md,
    padding: 12,
    gap: 8,
  },
  metricCell: {
    flex: 1,
    gap: 3,
  },
  metricLabel: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  metricValue: {
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  weightCompareRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-end',
  },
  weightStat: {
    gap: 2,
  },
  weightStatRight: {
    alignItems: 'flex-end',
  },
  weightStatValue: {
    fontSize: 20,
    fontWeight: '700',
    letterSpacing: -0.4,
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  gaugeWrap: {
    marginTop: -4,
  },
  taxBar: {
    height: 10,
    borderRadius: TOKENS.radius.pill,
    overflow: 'hidden',
    flexDirection: 'row',
    backgroundColor: TOKENS.colors.groupedFill,
  },
  taxSegment: {
    height: '100%',
  },
  taxLegend: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    flexWrap: 'wrap',
    gap: 10,
  },
  taxLegendItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  taxDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  taxLegendText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  lockoutRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 14,
  },
  lockoutTextWrap: {
    flex: 1,
    gap: 4,
  },
  lockoutTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  lockoutSubtitle: {
    fontSize: 12,
    lineHeight: 17,
    color: TOKENS.colors.textSecondary,
  },
});
