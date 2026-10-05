import React from 'react';
import { Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { GhostButton, PrimaryButton } from '../components/Buttons';
import { IconTriangle } from '../components/Icons';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_TAX_HARVEST_LOTS } from '../data/mockData';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';

export const TaxAlphaScreen: React.FC = () => {
  const annualExemptionLimit = 125000;
  const utilizedExemption = 82500;
  const remainingExemption = annualExemptionLimit - utilizedExemption;
  const cashSavedInHand = utilizedExemption * 0.125;

  const handleExportCA = () => {
    Alert.alert(
      'ITR-Ready Tax Dossier Exported',
      'Section 45(2A) compliant FIFO capital gains ledger and SHA-256 audit manifest generated. Sent to your registered email for your Chartered Accountant.'
    );
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.contentContainer} showsVerticalScrollIndicator={false}>
      <ScreenIntro
        eyebrow="Mathematical arbitrage"
        title="Section 112A tax vault"
        sub="The first ₹1,25,000 of equity LTCG is legally tax-free in India every financial year. Our engine systematically harvests this exemption to step up your cost basis."
      />

      <View style={styles.meterCard}>
        <View style={styles.meterHeadRow}>
          <Text style={styles.meterHeadLabel}>FY 2026–27 tax-free LTCG quota</Text>
          <View style={styles.greenPill}>
            <Text style={styles.greenPillText}>+{formatINR(cashSavedInHand)} saved</Text>
          </View>
        </View>

        <Text style={styles.meterNumbers}>
          {formatINR(utilizedExemption)}
          <Text style={styles.meterDenom}> / {formatINR(annualExemptionLimit)}</Text>
        </Text>

        <View style={styles.progressBarBg}>
          <View style={[styles.progressBarFill, { width: `${(utilizedExemption / annualExemptionLimit) * 100}%` }]} />
        </View>

        <View style={styles.remainBox}>
          <Text style={styles.remainLabel}>Remaining tax-free</Text>
          <Text style={styles.remainVal}>{formatINR(remainingExemption)}</Text>
          <Text style={styles.meterSubText}>Window closes 31 March</Text>
        </View>
      </View>

      <View style={styles.sectionCard}>
        <View style={styles.sectionHeadRow}>
          <View style={{ flex: 1, paddingRight: 8 }}>
            <Text style={styles.sectionTitle}>March basis reset queue</Text>
            <Text style={styles.sectionSub}>Long-term winning lots eligible for tax-free wash reset</Text>
          </View>
          <View style={styles.goldBadge}>
            <Text style={styles.goldBadgeText}>{MOCK_TAX_HARVEST_LOTS.length} lots</Text>
          </View>
        </View>

        {MOCK_TAX_HARVEST_LOTS.map((lot, idx) => (
          <View key={lot.ticker} style={[styles.lotRow, idx !== MOCK_TAX_HARVEST_LOTS.length - 1 && styles.rowBorder]}>
            <View style={styles.lotLeft}>
              <View style={styles.lotTickerRow}>
                <Text style={styles.lotTicker}>{lot.ticker}</Text>
                <Text style={styles.lotDays}>{lot.holdingPeriodDays} days</Text>
              </View>
              <Text style={styles.lotDetail}>
                {lot.shares} shares · buy {formatINR(lot.buyPrice)} → now {formatINR(lot.currentPrice)}
              </Text>
            </View>

            <View style={styles.lotRight}>
              <Text style={styles.lotGain}>+{formatINR(lot.gainINR)}</Text>
              <Text style={styles.lotTaxSaved}>100% tax-free</Text>
            </View>
          </View>
        ))}

        <PrimaryButton
          label="Reset qualifying lots"
          style={{ marginTop: 12 }}
          onPress={() =>
            Alert.alert('Automated Basis Reset Scheduled', 'Crucible will automatically reset qualifying lots during the March pre-close window.')
          }
        />
      </View>

      <View style={styles.auditCard}>
        <View style={styles.auditTopRow}>
          <Text style={styles.auditBadge}>SEBI & ITR audit vault</Text>
          <IconTriangle size={14} color={COLORS.gold} />
        </View>
        <Text style={styles.auditTitle}>CA co-pilot & FIFO ledger</Text>
        <Text style={styles.auditDesc}>
          Export pre-formatted Section 45(2A) capital gains statements with cryptographic SHA-256 compliance manifests. Hand them
          to your Chartered Accountant in 60 seconds.
        </Text>

        <GhostButton label="Export ITR-2 / ITR-3 pack" showArrow onPress={handleExportCA} style={{ marginTop: 4 }} />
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
  meterCard: {
    ...CARD,
    padding: SPACING.lg,
  },
  meterHeadRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
    gap: 8,
  },
  meterHeadLabel: {
    ...TYPE.label,
    color: COLORS.goldDark,
    flex: 1,
  },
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
  meterNumbers: {
    ...TYPE.metric,
    fontSize: 28,
    marginVertical: 6,
  },
  meterDenom: {
    fontFamily: FONTS.serifRegular,
    fontSize: 16,
    color: COLORS.dim,
  },
  progressBarBg: {
    height: 7,
    backgroundColor: COLORS.cream3,
    borderRadius: 4,
    overflow: 'hidden',
    marginVertical: 8,
  },
  progressBarFill: {
    height: '100%',
    backgroundColor: COLORS.emerald,
    borderRadius: 4,
  },
  remainBox: {
    marginTop: 8,
    backgroundColor: COLORS.surfaceSoft,
    borderRadius: RADIUS.sm,
    padding: 12,
  },
  remainLabel: {
    ...TYPE.label,
    marginBottom: 2,
  },
  remainVal: {
    ...TYPE.metricSm,
    fontSize: 22,
    marginBottom: 2,
  },
  meterSubText: {
    fontFamily: FONTS.sans,
    fontSize: 11.5,
    color: COLORS.body,
  },
  sectionCard: {
    ...CARD,
  },
  sectionHeadRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 12,
  },
  sectionTitle: {
    ...TYPE.section,
    marginBottom: 2,
  },
  sectionSub: {
    ...TYPE.caption,
  },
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
    paddingVertical: 10,
  },
  rowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: COLORS.line,
  },
  lotLeft: {
    flex: 1,
  },
  lotTickerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 2,
  },
  lotTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  lotDays: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10,
    color: COLORS.dim,
    backgroundColor: COLORS.surfaceSoft,
    paddingHorizontal: 6,
    paddingVertical: 1,
    borderRadius: 3,
    overflow: 'hidden',
  },
  lotDetail: {
    fontFamily: FONTS.sans,
    fontSize: 11,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  lotRight: {
    alignItems: 'flex-end',
  },
  lotGain: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.emerald,
    marginBottom: 1,
    fontVariant: ['tabular-nums'],
  },
  lotTaxSaved: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10,
    color: COLORS.emerald,
  },
  auditCard: {
    ...CARD,
    backgroundColor: COLORS.cream,
    borderColor: COLORS.lineMedium,
  },
  auditTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
  },
  auditBadge: {
    ...TYPE.eyebrow,
    color: COLORS.goldDark,
    marginBottom: 0,
  },
  auditTitle: {
    ...TYPE.title,
    marginBottom: 6,
  },
  auditDesc: {
    ...TYPE.body,
    fontSize: 12.5,
    marginBottom: 14,
  },
});
