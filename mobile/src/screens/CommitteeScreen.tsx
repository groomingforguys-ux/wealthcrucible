import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from 'react-native';
import { BackRow } from '../components/BackRow';
import { IconCommittee } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_STRESS_SCENARIOS } from '../data/mockData';
import { fetchStressScenarios } from '../lib/api';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';
import { StressScenario } from '../types';

interface CommitteeScreenProps {
  onBack?: () => void;
}

export const CommitteeScreen: React.FC<CommitteeScreenProps> = ({ onBack }) => {
  const [scenarios, setScenarios] = useState<StressScenario[]>(MOCK_STRESS_SCENARIOS);
  const [activeScenarioId, setActiveScenarioId] = useState(MOCK_STRESS_SCENARIOS[0].id);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const loadStress = useCallback(async () => {
    setLoading(true);
    const res = await fetchStressScenarios();
    setScenarios(res.scenarios);
    if (res.scenarios.length > 0) {
      setActiveScenarioId((prev) =>
        res.scenarios.some((s) => s.id === prev) ? prev : res.scenarios[0].id
      );
    }
    setIsOffline(!res.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadStress();
  }, [loadStress]);

  const activeScenario = scenarios.find((s) => s.id === activeScenarioId) || scenarios[0];

  const agents = [
    { name: 'Research', role: 'Earnings quality & moat score', dispatch: 'Upgraded private banks after Q2 NIM resilience.' },
    { name: 'Risk', role: 'Covariance & drawdown limits', dispatch: 'VIX at 13.8. Cash sweep buffer steady at 10%.' },
    { name: 'Allocation', role: 'cvxpy quadratic knapsack', dispatch: 'Solved optimal integer weights for 15 scrips.' },
    { name: 'Tax', role: 'Section 112A & FIFO ledger', dispatch: 'Identified 3 lots for March cost-basis reset.' },
    { name: 'Execution', role: 'Broker OAuth 2FA dispatch', dispatch: 'Standby for 1-tap client biometric consent.' },
    { name: 'Monitoring', role: 'EOD factor & drift watcher', dispatch: 'EOD drift computed across all active client Demats.' },
  ];

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer} showsVerticalScrollIndicator={false}>
      {onBack && <BackRow label="Mandate" onPress={onBack} />}
      <ScreenIntro
        eyebrow="Quantitative committee"
        title="Six mandates. One committee."
        sub="Real-time telemetry from the specialised models managing your portfolio. Each model has one job; you confirm every ticket in your Demat."
      />

      <View style={styles.stressCard}>
        <View style={styles.stressHeadRow}>
          <Text style={styles.stressBadge}>Aladdin-style stress engine</Text>
          {loading ? (
            <ActivityIndicator size="small" color={COLORS.gold} />
          ) : isOffline ? (
            <PressScale onPress={loadStress}>
              <Text style={styles.retryText}>Cached · Retry</Text>
            </PressScale>
          ) : (
            <IconCommittee size={16} color={COLORS.gold} />
          )}
        </View>

        <Text style={styles.stressTitle}>Simulate extreme market shocks</Text>
        <Text style={styles.stressSub}>See how multi-factor constraints defend your capital against external macro crises.</Text>

        <View style={styles.scenarioPillsRow}>
          {scenarios.map((s) => {
            const isSelected = s.id === activeScenarioId;
            return (
              <PressScale
                key={s.id}
                style={[styles.scenarioPill, isSelected && styles.scenarioPillActive]}
                onPress={() => setActiveScenarioId(s.id)}
              >
                <Text style={[styles.scenarioPillText, isSelected && styles.scenarioPillTextActive]}>{s.name}</Text>
              </PressScale>
            );
          })}
        </View>

        <View style={styles.impactCard}>
          <Text style={styles.impactDesc}>{activeScenario.description}</Text>

          <View style={styles.impactGrid}>
            <View style={styles.impactCol}>
              <Text style={styles.impactColLabel}>Nifty 50 TRI</Text>
              <Text style={styles.niftyLoss}>{activeScenario.projectedNiftyImpact}%</Text>
            </View>
            <View style={styles.impactCol}>
              <Text style={styles.impactColLabel}>Sikka CORE</Text>
              <Text style={styles.portfolioLoss}>{activeScenario.projectedPortfolioImpact}%</Text>
            </View>
            <View style={styles.impactCol}>
              <Text style={styles.impactColLabel}>Alpha shield</Text>
              <Text style={styles.alphaShield}>+{activeScenario.alphaDefense}%</Text>
            </View>
          </View>
        </View>
      </View>

      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>Agent committee status</Text>
        {agents.map((agent, i) => (
          <View key={agent.name} style={[styles.agentRow, i !== agents.length - 1 && styles.rowBorder]}>
            <View style={styles.agentTopLine}>
              <Text style={styles.agentName}>{agent.name}</Text>
              <View style={styles.statusRow}>
                <View style={styles.liveDot} />
                <Text style={styles.agentStatus}>Active</Text>
              </View>
            </View>
            <Text style={styles.agentRole}>{agent.role}</Text>
            <Text style={styles.agentDispatch}>“{agent.dispatch}”</Text>
          </View>
        ))}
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
  stressCard: {
    ...CARD,
  },
  stressHeadRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  retryText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10,
    color: COLORS.goldDark,
  },
  stressBadge: {
    ...TYPE.eyebrow,
    color: COLORS.goldDark,
    marginBottom: 0,
  },
  stressTitle: {
    ...TYPE.title,
    marginBottom: 4,
  },
  stressSub: {
    ...TYPE.body,
    fontSize: 12.5,
    marginBottom: 14,
  },
  scenarioPillsRow: {
    gap: 6,
    marginBottom: 12,
  },
  scenarioPill: {
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: RADIUS.sm,
  },
  scenarioPillActive: {
    backgroundColor: COLORS.green,
    borderColor: COLORS.green,
  },
  scenarioPillText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 12,
    color: COLORS.body,
  },
  scenarioPillTextActive: {
    fontFamily: FONTS.sansSemibold,
    color: COLORS.inverse,
  },
  impactCard: {
    backgroundColor: COLORS.cream2,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
  },
  impactDesc: {
    fontFamily: FONTS.serifItalic,
    fontSize: 13,
    color: COLORS.body,
    marginBottom: 14,
    lineHeight: 18,
  },
  impactGrid: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  impactCol: {
    alignItems: 'center',
  },
  impactColLabel: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9.5,
    color: COLORS.dim,
    letterSpacing: 0.5,
    textTransform: 'uppercase',
    marginBottom: 4,
  },
  niftyLoss: {
    fontFamily: FONTS.serifRegular,
    fontSize: 18,
    color: COLORS.danger,
    fontVariant: ['tabular-nums'],
  },
  portfolioLoss: {
    fontFamily: FONTS.serifRegular,
    fontSize: 18,
    color: COLORS.goldHover,
    fontVariant: ['tabular-nums'],
  },
  alphaShield: {
    fontFamily: FONTS.serifRegular,
    fontSize: 18,
    color: COLORS.emerald,
    fontVariant: ['tabular-nums'],
  },
  sectionCard: {
    ...CARD,
  },
  sectionTitle: {
    ...TYPE.section,
    marginBottom: 8,
  },
  agentRow: {
    paddingVertical: 12,
  },
  rowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: COLORS.line,
  },
  agentTopLine: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 2,
  },
  agentName: {
    fontFamily: FONTS.serif,
    fontSize: 15,
    color: COLORS.green,
  },
  statusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  liveDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: COLORS.emerald,
  },
  agentStatus: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10,
    color: COLORS.emerald,
    letterSpacing: 0.4,
    textTransform: 'uppercase',
  },
  agentRole: {
    fontFamily: FONTS.sans,
    fontSize: 11,
    color: COLORS.dim,
    marginBottom: 4,
  },
  agentDispatch: {
    fontFamily: FONTS.serifItalic,
    fontSize: 12.5,
    color: COLORS.body,
    lineHeight: 17,
  },
});
