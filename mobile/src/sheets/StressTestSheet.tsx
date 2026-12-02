import React, { useMemo, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import {
  IconShield,
  MoneyText,
  NativeSheet,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { STRESS_SCENARIOS } from '../services/wealthApi';
import { TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { formatPct } from '../utils/format';
import { triggerSelectionHaptic } from '../utils/haptics';

export const StressTestSheet: React.FC = () => {
  const { stressTestSheetOpen, closeStressTestSheet } = useWealth();
  const [selectedId, setSelectedId] = useState<string>(STRESS_SCENARIOS[0].id);

  const scenario = useMemo(
    () =>
      STRESS_SCENARIOS.find((s) => s.id === selectedId) ?? STRESS_SCENARIOS[0],
    [selectedId]
  );

  const maxDrawdown = Math.max(
    Math.abs(scenario.portfolioImpactPct),
    Math.abs(scenario.niftyImpactPct),
    1
  );
  const portfolioBarWidth = Math.round(
    (Math.abs(scenario.portfolioImpactPct) / maxDrawdown) * 100
  );
  const niftyBarWidth = Math.round(
    (Math.abs(scenario.niftyImpactPct) / maxDrawdown) * 100
  );
  const relativeCushionPct = Math.round(
    ((Math.abs(scenario.niftyImpactPct) -
      Math.abs(scenario.portfolioImpactPct)) /
      Math.abs(scenario.niftyImpactPct)) *
      100
  );

  return (
    <NativeSheet
      visible={stressTestSheetOpen}
      onClose={closeStressTestSheet}
      title="Macro Stress Test Lab"
      subtitle="Simulate market shocks across your Direct Demat holdings"
    >
      <View style={styles.content}>
        {/* Scenario Pills */}
        <View style={styles.pillsWrap}>
          {STRESS_SCENARIOS.map((item) => {
            const active = item.id === scenario.id;
            return (
              <Pressable
                key={item.id}
                onPress={() => {
                  triggerSelectionHaptic();
                  setSelectedId(item.id);
                }}
                style={({ pressed }) => [
                  styles.scenarioPill,
                  active && styles.scenarioPillActive,
                  pressed && styles.pressedScale,
                ]}
              >
                <Text
                  style={[
                    styles.scenarioPillText,
                    active && styles.scenarioPillTextActive,
                  ]}
                >
                  {item.label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {/* Scenario Headline */}
        <SurfaceCard variant="grouped" padding={14} style={styles.headlineCard}>
          <Text style={styles.headlineLabel}>Scenario Assumption</Text>
          <Text style={styles.headlineText}>{scenario.headline}</Text>
        </SurfaceCard>

        {/* Side-by-Side Drawdown Comparison */}
        <View style={styles.compareRow}>
          <SurfaceCard padding={16} style={[styles.compareCard, styles.sikkaCard]}>
            <Text style={styles.compareEyebrow}>Your Sikka Portfolio</Text>
            <Text style={styles.sikkaImpactPct}>
              {formatPct(scenario.portfolioImpactPct)}
            </Text>
            <MoneyText
              amount={scenario.portfolioImpactINR}
              signed
              style={styles.sikkaImpactINR}
            />
            <View style={styles.barTrack}>
              <View
                style={[
                  styles.barFill,
                  {
                    width: `${portfolioBarWidth}%`,
                    backgroundColor: TOKENS.colors.emerald,
                  },
                ]}
              />
            </View>
          </SurfaceCard>

          <SurfaceCard padding={16} style={styles.compareCard}>
            <Text style={styles.compareEyebrow}>Nifty 50 Benchmark</Text>
            <Text style={styles.niftyImpactPct}>
              {formatPct(scenario.niftyImpactPct)}
            </Text>
            <Text style={styles.niftySubLabel}>Index Drawdown</Text>
            <View style={styles.barTrack}>
              <View
                style={[
                  styles.barFill,
                  {
                    width: `${niftyBarWidth}%`,
                    backgroundColor: TOKENS.colors.red,
                  },
                ]}
              />
            </View>
          </SurfaceCard>
        </View>

        {/* Defensive Sleeve Cushion Card */}
        <SurfaceCard padding={18} style={styles.cushionCard}>
          <View style={styles.cushionHeader}>
            <View style={styles.cushionTitleRow}>
              <IconShield size={18} color={TOKENS.colors.emerald} />
              <Text style={TYPOGRAPHY.cardTitle}>Defensive Cushion</Text>
            </View>
            <StatusPill
              label={`${relativeCushionPct}% Less Drawdown`}
              tone="emerald"
            />
          </View>

          <Text style={styles.cushionSleeve}>{scenario.cushionSleeve}</Text>
          <Text style={styles.cushionNote}>{scenario.cushionNote}</Text>
        </SurfaceCard>
      </View>
    </NativeSheet>
  );
};

const styles = StyleSheet.create({
  content: {
    gap: 14,
  },
  pillsWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  scenarioPill: {
    paddingHorizontal: 13,
    paddingVertical: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
  },
  scenarioPillActive: {
    backgroundColor: TOKENS.colors.darkCard,
    borderColor: TOKENS.colors.darkCard,
  },
  scenarioPillText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  scenarioPillTextActive: {
    color: TOKENS.colors.textInverse,
  },
  pressedScale: {
    transform: [{ scale: 0.98 }],
  },
  headlineCard: {
    gap: 4,
  },
  headlineLabel: {
    fontSize: 11,
    fontWeight: '600',
    textTransform: 'uppercase',
    letterSpacing: 0.6,
    color: TOKENS.colors.textTertiary,
  },
  headlineText: {
    fontSize: 14,
    fontWeight: '500',
    color: TOKENS.colors.textPrimary,
  },
  compareRow: {
    flexDirection: 'row',
    gap: 10,
  },
  compareCard: {
    flex: 1,
    gap: 6,
  },
  sikkaCard: {
    borderColor: 'rgba(13, 148, 104, 0.22)',
  },
  compareEyebrow: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  sikkaImpactPct: {
    fontSize: 24,
    fontWeight: '700',
    letterSpacing: -0.6,
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  sikkaImpactINR: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  niftyImpactPct: {
    fontSize: 24,
    fontWeight: '700',
    letterSpacing: -0.6,
    color: TOKENS.colors.red,
    ...TABULAR_NUMS,
  },
  niftySubLabel: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
  barTrack: {
    marginTop: 4,
    height: 6,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
    overflow: 'hidden',
  },
  barFill: {
    height: '100%',
    borderRadius: TOKENS.radius.pill,
  },
  cushionCard: {
    gap: 8,
  },
  cushionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  cushionTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 7,
  },
  cushionSleeve: {
    fontSize: 15,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  cushionNote: {
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textSecondary,
  },
});
