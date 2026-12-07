import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import {
  IconChevronRight,
  IconShield,
  NativeSheet,
  StatusPill,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS } from '../theme/tokens';
import { formatINR } from '../utils/format';
import { triggerSelectionHaptic } from '../utils/haptics';

export const HealthCheckSheet: React.FC = () => {
  const {
    healthCheckSheetOpen,
    closeHealthCheckSheet,
    driftPct,
    isDriftActionable,
    ltcgUsedINR,
    ltcgAnnualLimitINR,
    openRebalanceSheet,
    setActiveTab,
  } = useWealth();

  const ltcgRemaining = Math.max(0, ltcgAnnualLimitINR - ltcgUsedINR);
  const score = isDriftActionable ? 92 : 98;

  return (
    <NativeSheet
      visible={healthCheckSheetOpen}
      onClose={closeHealthCheckSheet}
      title="Portfolio Health Check"
      subtitle="Benchmark XIRR, concentration & fee-drag audit"
    >
      {/* Score Banner */}
      <View style={styles.heroCard}>
        <View style={styles.heroTop}>
          <View style={styles.scoreBadge}>
            <IconShield size={15} color={TOKENS.colors.emerald} />
            <Text style={styles.scoreLabel}>Health score · {score} / 100</Text>
          </View>
          <StatusPill label="+4.2% vs Nifty 50" tone="emerald" />
        </View>
        <Text style={styles.heroHeadline}>
          Zero mutual-fund commission drag across 14 Direct Demat holdings.
        </Text>
      </View>

      {/* Diagnostic Checks */}
      <Text style={styles.eyebrow}>Diagnostic audit</Text>

      <Pressable
        onPress={() => {
          triggerSelectionHaptic();
          closeHealthCheckSheet();
          if (isDriftActionable) openRebalanceSheet();
        }}
        style={({ pressed }) => [styles.auditRow, styles.rowDivider, pressed && { opacity: 0.7 }]}
      >
        <View style={styles.auditLeft}>
          <Text style={styles.auditTitle}>Concentration & Drift</Text>
          <Text style={styles.auditSub}>
            {isDriftActionable
              ? `2 stocks slightly overweight (${driftPct.toFixed(1)}% drift) · 1-tap trim ready`
              : 'All 14 holdings within your target drift band'}
          </Text>
        </View>
        <StatusPill
          label={isDriftActionable ? 'Actionable' : 'Healthy'}
          tone={isDriftActionable ? 'amber' : 'emerald'}
        />
        {isDriftActionable && <IconChevronRight size={15} color={TOKENS.colors.textTertiary} />}
      </Pressable>

      <Pressable
        onPress={() => {
          triggerSelectionHaptic();
          closeHealthCheckSheet();
          setActiveTab('tax');
        }}
        style={({ pressed }) => [styles.auditRow, styles.rowDivider, pressed && { opacity: 0.7 }]}
      >
        <View style={styles.auditLeft}>
          <Text style={styles.auditTitle}>Section 112A Tax Efficiency</Text>
          <Text style={styles.auditSub}>
            {ltcgRemaining > 0
              ? `${formatINR(ltcgRemaining)} tax-free LTCG quota left before Mar 31`
              : 'Annual ₹1,25,000 tax-free LTCG quota fully utilized'}
          </Text>
        </View>
        <StatusPill
          label={ltcgRemaining > 0 ? 'Harvest' : 'Maxed'}
          tone="emerald"
        />
        <IconChevronRight size={15} color={TOKENS.colors.textTertiary} />
      </Pressable>

      <View style={styles.auditRow}>
        <View style={styles.auditLeft}>
          <Text style={styles.auditTitle}>Expense & Regular-Plan Drag</Text>
          <Text style={styles.auditSub}>
            0.00% distributor trail commissions · Held in your own Demat
          </Text>
        </View>
        <StatusPill label="Optimal" tone="emerald" />
      </View>
    </NativeSheet>
  );
};

const styles = StyleSheet.create({
  heroCard: {
    backgroundColor: TOKENS.colors.emeraldSoft,
    borderRadius: 16,
    padding: 16,
    marginBottom: 20,
    gap: 8,
  },
  heroTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  scoreBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  scoreLabel: {
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.6,
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  heroHeadline: {
    fontSize: 15,
    lineHeight: 21,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  eyebrow: {
    fontSize: 11,
    fontWeight: '600',
    letterSpacing: 0.7,
    color: TOKENS.colors.textTertiary,
    marginBottom: 6,
  },
  auditRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 14,
    gap: 10,
  },
  rowDivider: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  auditLeft: {
    flex: 1,
    minWidth: 0,
  },
  auditTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  auditSub: {
    marginTop: 3,
    fontSize: 12,
    lineHeight: 17,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
});
