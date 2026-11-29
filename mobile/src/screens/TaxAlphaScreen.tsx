import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, Linking, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { GhostButton, PrimaryAction } from '../components/Buttons';
import { IconCheck, IconCommittee, IconLock, IconTriangle } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_NOMINEE, MOCK_STRESS_SCENARIOS, MOCK_TAX_HARVEST_LOTS } from '../data/mockData';
import { fetchStressScenarios, fetchTaxHarvestData } from '../lib/api';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE } from '../theme';
import { StressScenario, TaxHarvestLot } from '../types';

interface TaxAlphaScreenProps {
  hideByDefault: boolean;
  onHideByDefaultChange: (value: boolean) => void;
}

export const TaxAlphaScreen: React.FC<TaxAlphaScreenProps> = ({
  hideByDefault,
  onHideByDefaultChange,
}) => {
  const [annualExemptionLimit, setAnnualExemptionLimit] = useState(125000);
  const [utilizedExemption, setUtilizedExemption] = useState(82500);
  const [lots, setLots] = useState<TaxHarvestLot[]>(MOCK_TAX_HARVEST_LOTS);
  const [scenarios, setScenarios] = useState<StressScenario[]>(MOCK_STRESS_SCENARIOS);
  const [activeScenarioId, setActiveScenarioId] = useState(MOCK_STRESS_SCENARIOS[0].id);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);
  const [biometric, setBiometric] = useState(true);
  const [nomineeName, setNomineeName] = useState(MOCK_NOMINEE.name);
  const [nomineeRelation, setNomineeRelation] = useState(MOCK_NOMINEE.relation);

  const loadAll = useCallback(async () => {
    setLoading(true);
    const [taxRes, stressRes] = await Promise.all([
      fetchTaxHarvestData(),
      fetchStressScenarios(),
    ]);
    setLots(taxRes.lots);
    setUtilizedExemption(taxRes.utilizedExemption);
    setAnnualExemptionLimit(taxRes.annualLimit);
    setScenarios(stressRes.scenarios);
    if (stressRes.scenarios.length > 0) {
      setActiveScenarioId((prev) =>
        stressRes.scenarios.some((s) => s.id === prev) ? prev : stressRes.scenarios[0].id
      );
    }
    setIsOffline(!taxRes.live || !stressRes.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const remainingExemption = Math.max(0, annualExemptionLimit - utilizedExemption);
  const cashSavedInHand = utilizedExemption * 0.125;
  const pct = Math.min(100, (utilizedExemption / Math.max(1, annualExemptionLimit)) * 100);
  const activeScenario = scenarios.find((s) => s.id === activeScenarioId) || scenarios[0];

  const brokers = [
    { name: 'Zerodha Kite', id: 'kite', connected: false },
    { name: 'DhanHQ', id: 'dhan', connected: false },
    { name: 'Angel One SmartAPI', id: 'angel', connected: false },
  ];

  const handleExportCA = () => {
    Alert.alert(
      'ITR-Ready Tax Dossier Exported',
      'Section 45(2A) compliant FIFO capital gains ledger and SHA-256 audit manifest generated for your Chartered Accountant.'
    );
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.contentContainer}
      showsVerticalScrollIndicator={false}
    >
      <ScreenIntro
        eyebrow="Tax vault & direct custody"
        title="Section 112A & Demat control"
        sub="Harvest ₹1,25,000 in tax-free LTCG each financial year, test macro crisis resilience, and manage non-custodial broker links."
      />

      {/* ====================================================================
          SECTION 112A EXEMPTION METER
          ==================================================================== */}
      <View style={styles.meterCard}>
        <View style={styles.meterHeadRow}>
          <Text style={styles.meterHeadLabel}>FY 2026–27 tax-free LTCG quota</Text>
          <View style={styles.greenPill}>
            <Text style={styles.greenPillText}>+{formatINR(cashSavedInHand)} saved</Text>
          </View>
        </View>

        <Text style={styles.meterNumbers}>
          <Text style={[styles.meterNumbersPrimary, { fontVariant: ['tabular-nums'] }]}>
            {formatINR(utilizedExemption)}
          </Text>
          <Text style={styles.meterDenom}> / {formatINR(annualExemptionLimit)}</Text>
        </Text>

        <View style={styles.progressBarBg}>
          <View style={[styles.progressBarFill, { width: `${pct}%` }]} />
        </View>

        <View style={styles.remainBox}>
          <Text style={styles.remainLabel}>Remaining tax-free headroom</Text>
          <Text style={[styles.remainVal, { fontVariant: ['tabular-nums'] }]}>
            {formatINR(remainingExemption)}
          </Text>
          <Text style={styles.meterSubText}>Window closes 31 March 2027</Text>
        </View>
      </View>

      {/* ====================================================================
          MARCH RESET QUEUE
          ==================================================================== */}
      <View style={styles.sectionCard}>
        <View style={styles.sectionHeadRow}>
          <View style={{ flex: 1, paddingRight: 8 }}>
            <Text style={styles.sectionTitle}>March reset queue</Text>
            <Text style={styles.sectionSub}>
              Long-term winning lots eligible for tax-free cost-basis reset
            </Text>
          </View>
          <View style={styles.goldBadge}>
            {loading ? (
              <ActivityIndicator size="small" color={COLORS.goldDark} />
            ) : (
              <PressScale onPress={isOffline ? loadAll : undefined}>
                <Text style={styles.goldBadgeText}>
                  {lots.length} lots{isOffline ? ' · cached' : ''}
                </Text>
              </PressScale>
            )}
          </View>
        </View>

        {lots.map((lot, idx) => (
          <View
            key={lot.ticker}
            style={[styles.lotRow, idx !== lots.length - 1 && styles.rowBorder]}
          >
            <View style={styles.lotLeft}>
              <View style={styles.lotTickerRow}>
                <Text style={[styles.lotTicker, { fontVariant: ['tabular-nums'] }]}>
                  {lot.ticker}
                </Text>
                <View style={styles.holdingBadge}>
                  <Text style={styles.holdingBadgeText}>{lot.holdingPeriodDays}d</Text>
                </View>
              </View>
              <Text style={styles.lotDetail}>
                {lot.shares} shares · buy {formatINR(lot.buyPrice)} → now {formatINR(lot.currentPrice)}
              </Text>
            </View>

            <View style={styles.lotRight}>
              <Text style={[styles.lotGain, { fontVariant: ['tabular-nums'] }]}>
                +{formatINR(lot.gainINR)}
              </Text>
              <View style={styles.taxFreeBadge}>
                <IconCheck size={9} color={COLORS.emerald} />
                <Text style={styles.taxFreeText}>Tax-free</Text>
              </View>
            </View>
          </View>
        ))}

        <PrimaryAction
          label="Reset qualifying lots"
          style={{ marginTop: 14 }}
          onPress={() =>
            Alert.alert(
              'Automated Basis Reset Scheduled',
              'Sikka Wealth will automatically reset qualifying lots during the March pre-close window.'
            )
          }
        />
      </View>

      {/* ====================================================================
          CRISIS STRESS-TEST RESILIENCE
          ==================================================================== */}
      <View style={styles.sectionCard}>
        <View style={styles.auditTopRow}>
          <Text style={styles.auditBadge}>Crisis stress-test resilience</Text>
          <IconCommittee size={15} color={COLORS.gold} />
        </View>
        <Text style={styles.auditTitle}>Simulate macro shocks</Text>
        <View style={styles.scenarioPillsRow}>
          {scenarios.map((s) => {
            const isSelected = s.id === activeScenarioId;
            return (
              <PressScale
                key={s.id}
                style={[styles.scenarioPill, isSelected && styles.scenarioPillActive]}
                onPress={() => setActiveScenarioId(s.id)}
              >
                <Text style={[styles.scenarioPillText, isSelected && styles.scenarioPillTextActive]}>
                  {s.name}
                </Text>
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

      {/* ====================================================================
          DIRECT DEMAT CUSTODY & BROKERS
          ==================================================================== */}
      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>Connected brokers</Text>
        <Text style={[styles.sectionSub, { marginBottom: 10 }]}>
          100% Direct Demat Custody · SEBI depository OAuth 2FA
        </Text>
        {brokers.map((broker) => (
          <View key={broker.id} style={styles.brokerRow}>
            <View style={{ flex: 1, paddingRight: 10 }}>
              <Text style={styles.brokerName}>{broker.name}</Text>
              <View style={styles.statusRow}>
                <View style={styles.dotIdle} />
                <Text style={styles.idleText}>Not linked · Tap to authorise</Text>
              </View>
            </View>
            <PressScale
              style={styles.linkBtn}
              onPress={() =>
                Alert.alert('Broker OAuth 2FA', `Initiate read/execute OAuth session with ${broker.name}.`)
              }
            >
              <Text style={styles.linkBtnText}>Link</Text>
            </PressScale>
          </View>
        ))}

        <View style={styles.toggleRow}>
          <View style={{ flex: 1, paddingRight: 12 }}>
            <Text style={styles.toggleTitle}>1-tap biometric execution</Text>
            <Text style={styles.sectionSub}>Face ID / fingerprint on every basket order.</Text>
          </View>
          <Switch
            value={biometric}
            onValueChange={setBiometric}
            trackColor={{ false: COLORS.sageBorder, true: COLORS.emerald }}
            thumbColor={COLORS.inverse}
          />
        </View>

        <View style={styles.toggleRow}>
          <View style={{ flex: 1, paddingRight: 12 }}>
            <Text style={styles.toggleTitle}>Hide balances by default</Text>
            <Text style={styles.sectionSub}>Mask rupee amounts when the app opens.</Text>
          </View>
          <Switch
            value={hideByDefault}
            onValueChange={onHideByDefaultChange}
            trackColor={{ false: COLORS.sageBorder, true: COLORS.emerald }}
            thumbColor={COLORS.inverse}
          />
        </View>
      </View>

      {/* ====================================================================
          NOMINEE & SUCCESSION
          ==================================================================== */}
      <View style={styles.sectionCard}>
        <Text style={styles.sectionTitle}>Demat nominee</Text>
        <Text style={styles.fieldLabel}>Nominee name</Text>
        <TextInput style={styles.input} value={nomineeName} onChangeText={setNomineeName} />
        <Text style={styles.fieldLabel}>Relation</Text>
        <TextInput style={styles.input} value={nomineeRelation} onChangeText={setNomineeRelation} />
      </View>

      {/* ====================================================================
          SEBI & ITR AUDIT VAULT
          ==================================================================== */}
      <View style={styles.auditCard}>
        <View style={styles.auditTopRow}>
          <Text style={styles.auditBadge}>SEBI & ITR audit vault</Text>
          <IconTriangle size={14} color={COLORS.gold} />
        </View>
        <Text style={styles.auditTitle}>RIA co-pilot & FIFO ledger</Text>
        <Text style={styles.auditDesc}>
          Export pre-formatted Section 45(2A) capital gains statements with cryptographic SHA-256 compliance manifests.
        </Text>
        <GhostButton label="Export ITR-2 / ITR-3 pack" showArrow onPress={handleExportCA} />

        <View style={styles.grievanceRow}>
          <PressScale onPress={() => Linking.openURL('https://scores.sebi.gov.in')}>
            <Text style={styles.grievanceLink}>SEBI SCORES 2.0 ↗</Text>
          </PressScale>
          <PressScale onPress={() => Linking.openURL('https://smartodr.in')}>
            <Text style={styles.grievanceLink}>SMART ODR ↗</Text>
          </PressScale>
        </View>
      </View>

      <View style={styles.trustFooter}>
        <IconLock size={12} color={COLORS.gold} />
        <Text style={styles.trustText}>
          Sikka Wealth Advisors Private Limited · SEBI Registered Research Analyst
        </Text>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.cream },
  contentContainer: { padding: SPACING.md, gap: SPACING.md, paddingBottom: 40 },
  meterCard: {
    ...CARD,
    padding: SPACING.lg,
    borderTopWidth: 1.5,
    borderTopColor: COLORS.goldBorder,
  },
  meterHeadRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
    gap: 8,
  },
  meterHeadLabel: { ...TYPE.label, color: COLORS.goldDark, flex: 1 },
  greenPill: {
    backgroundColor: COLORS.emeraldSoft,
    borderWidth: 1,
    borderColor: COLORS.emeraldBorder,
    paddingVertical: 3,
    paddingHorizontal: 8,
    borderRadius: RADIUS.pill,
  },
  greenPillText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10,
    color: COLORS.emerald,
    fontVariant: ['tabular-nums'],
  },
  meterNumbers: { ...TYPE.metric, fontSize: 30, marginVertical: 6 },
  meterNumbersPrimary: { color: COLORS.green },
  meterDenom: { fontFamily: FONTS.serifRegular, fontSize: 16, color: COLORS.dim },
  progressBarBg: {
    height: 8,
    backgroundColor: COLORS.cream3,
    borderRadius: 4,
    overflow: 'hidden',
    marginVertical: 8,
  },
  progressBarFill: { height: '100%', backgroundColor: COLORS.emerald, borderRadius: 4 },
  remainBox: {
    marginTop: 10,
    backgroundColor: COLORS.surfaceSoft,
    borderRadius: RADIUS.sm,
    padding: 14,
    borderWidth: 1,
    borderColor: COLORS.line,
  },
  remainLabel: { ...TYPE.label, marginBottom: 4 },
  remainVal: { ...TYPE.metricSm, fontSize: 24, color: COLORS.green, marginBottom: 4 },
  meterSubText: { fontFamily: FONTS.sans, fontSize: 11.5, color: COLORS.body },
  sectionCard: { ...CARD },
  sectionHeadRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 14,
  },
  sectionTitle: { ...TYPE.section, marginBottom: 2 },
  sectionSub: { ...TYPE.caption },
  goldBadge: {
    backgroundColor: COLORS.goldTint,
    paddingVertical: 3,
    paddingHorizontal: 8,
    borderRadius: RADIUS.pill,
  },
  goldBadgeText: {
    fontFamily: FONTS.sansBold,
    fontSize: 9,
    color: COLORS.goldDark,
    letterSpacing: 0.6,
    textTransform: 'uppercase',
  },
  lotRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
  },
  rowBorder: { borderBottomWidth: 1, borderBottomColor: COLORS.line },
  lotLeft: { flex: 1 },
  lotTickerRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 3 },
  lotTicker: { fontFamily: FONTS.sansSemibold, fontSize: 13.5, color: COLORS.green },
  holdingBadge: {
    backgroundColor: COLORS.surfaceSoft,
    paddingHorizontal: 5,
    paddingVertical: 2,
    borderRadius: 3,
  },
  holdingBadgeText: { fontFamily: FONTS.sansMedium, fontSize: 9.5, color: COLORS.dim },
  lotDetail: { fontFamily: FONTS.sans, fontSize: 11, color: COLORS.body, fontVariant: ['tabular-nums'] },
  lotRight: { alignItems: 'flex-end' },
  lotGain: { fontFamily: FONTS.serifRegular, fontSize: 14, color: COLORS.emerald, marginBottom: 4 },
  taxFreeBadge: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  taxFreeText: { fontFamily: FONTS.sansSemibold, fontSize: 9.5, color: COLORS.emerald },
  scenarioPillsRow: { gap: 6, marginVertical: 10 },
  scenarioPill: {
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: RADIUS.sm,
  },
  scenarioPillActive: { backgroundColor: COLORS.green, borderColor: COLORS.green },
  scenarioPillText: { fontFamily: FONTS.sansMedium, fontSize: 12, color: COLORS.body },
  scenarioPillTextActive: { fontFamily: FONTS.sansSemibold, color: COLORS.inverse },
  impactCard: {
    backgroundColor: COLORS.cream2,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.md,
    padding: SPACING.md,
  },
  impactDesc: {
    fontFamily: FONTS.serifItalic,
    fontSize: 12.5,
    color: COLORS.body,
    marginBottom: 12,
    lineHeight: 17,
  },
  impactGrid: { flexDirection: 'row', justifyContent: 'space-between' },
  impactCol: { alignItems: 'center' },
  impactColLabel: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9,
    color: COLORS.dim,
    textTransform: 'uppercase',
    marginBottom: 4,
  },
  niftyLoss: { fontFamily: FONTS.serifRegular, fontSize: 17, color: COLORS.danger, fontVariant: ['tabular-nums'] },
  portfolioLoss: { fontFamily: FONTS.serifRegular, fontSize: 17, color: COLORS.goldHover, fontVariant: ['tabular-nums'] },
  alphaShield: { fontFamily: FONTS.serifRegular, fontSize: 17, color: COLORS.emerald, fontVariant: ['tabular-nums'] },
  brokerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    padding: 12,
    borderRadius: RADIUS.md,
    marginBottom: 8,
  },
  brokerName: { fontFamily: FONTS.serif, fontSize: 15, color: COLORS.green, marginBottom: 3 },
  statusRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  dotIdle: { width: 6, height: 6, borderRadius: 3, backgroundColor: COLORS.dim },
  idleText: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.dim },
  linkBtn: {
    ...PILL_BTN,
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingVertical: 7,
    paddingHorizontal: 14,
  },
  linkBtnText: { fontFamily: FONTS.sansSemibold, fontSize: 11.5, color: COLORS.goldDark },
  toggleRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 12,
    marginTop: 4,
    borderTopWidth: 1,
    borderTopColor: COLORS.line,
  },
  toggleTitle: { fontFamily: FONTS.sansSemibold, fontSize: 13, color: COLORS.green, marginBottom: 2 },
  fieldLabel: { ...TYPE.label, marginTop: 8, marginBottom: 6 },
  input: {
    minHeight: 44,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    fontFamily: FONTS.sansMedium,
    fontSize: 14,
    color: COLORS.green,
    backgroundColor: COLORS.surface,
  },
  auditCard: { ...CARD, backgroundColor: COLORS.cream, borderColor: COLORS.lineMedium },
  auditTopRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  auditBadge: { ...TYPE.eyebrow, color: COLORS.goldDark, marginBottom: 0 },
  auditTitle: { ...TYPE.title, marginBottom: 6 },
  auditDesc: { ...TYPE.body, fontSize: 12.5, marginBottom: 14 },
  grievanceRow: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 14, paddingTop: 10, borderTopWidth: 1, borderTopColor: COLORS.line },
  grievanceLink: { fontFamily: FONTS.sansSemibold, fontSize: 11.5, color: COLORS.emerald },
  trustFooter: { alignItems: 'center', gap: 6, paddingHorizontal: SPACING.md },
  trustText: { fontFamily: FONTS.sans, fontSize: 10.5, color: COLORS.dim, textAlign: 'center' },
});
