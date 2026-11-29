import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, ScrollView, StyleSheet, Text, View } from 'react-native';
import { AccentGold, PrimaryAction, SecondaryGhost } from '../components/Buttons';
import { GhostButton, PrimaryAction as PrimaryButton } from '../components/Buttons';
import { IconCheck, IconClose, IconTriangle } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_TAX_HARVEST_LOTS } from '../data/mockData';
import { fetchTaxHarvestData } from '../lib/api';
import { COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE, CARD } from '../theme';
import { formatINR } from '../lib/format';
import { TaxHarvestLot } from '../types';

export const TaxAlphaScreen: React.FC = () => {
  const [annualExemptionLimit, setAnnualExemptionLimit] = useState(125000);
  const [utilizedExemption, setUtilizedExemption] = useState(82500);
  const [lots, setLots] = useState<TaxHarvestLot[]>(MOCK_TAX_HARVEST_LOTS);
  const [loading, setLoading] = useState(true);
  const [isOffline, setIsOffline] = useState(false);

  const loadTax = useCallback(async () => {
    setLoading(true);
    const res = await fetchTaxHarvestData();
    setLots(res.lots);
    setUtilizedExemption(res.utilizedExemption);
    setAnnualExemptionLimit(res.annualLimit);
    setIsOffline(!res.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadTax();
  }, [loadTax]);

  const remainingExemption = Math.max(0, annualExemptionLimit - utilizedExemption);
  const cashSavedInHand = utilizedExemption * 0.125;

  const handleExportCA = () => {
    Alert.alert(
      'ITR-Ready Tax Dossier Exported',
      'Section 45(2A) compliant FIFO capital gains ledger and SHA-256 audit manifest generated. Sent to your registered email for your Chartered Accountant.'
    );
  };

  const pct = (utilizedExemption / annualExemptionLimit) * 100;

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.contentContainer}
      showsVerticalScrollIndicator={false}
    >
      <ScreenIntro
        eyebrow="Mathematical arbitrage"
        title="Section 112A tax vault"
        sub="The first ₹1,25,000 of equity LTCG is legally tax-free in India every financial year. Our engine systematically harvests this exemption to step up your cost basis."
      />

      {/* ====================================================================
          EXEMPTION PROGRESS BAR — Elite wealth-retention instrument
          ==================================================================== */}
      <View style={styles.meterCard}>
        <View style={styles.meterHeadRow}>
          <Text style={styles.meterHeadLabel}>
            FY 2026–27 tax-free LTCG quota
          </Text>
          <View style={styles.greenPill}>
            <Text style={styles.greenPillText}>
              +{formatINR(cashSavedInHand)} saved
            </Text>
          </View>
        </View>

        <Text style={styles.meterNumbers}>
          <Text
            style={[
              styles.meterNumbersPrimary,
              { fontVariant: ['tabular-nums'] },
            ]}
          >
            {formatINR(utilizedExemption)}
          </Text>
          <Text style={styles.meterDenom}> / {formatINR(annualExemptionLimit)}</Text>
        </Text>

        {/* Progress bar with gold gradient feel */}
        <View style={styles.progressBarBg}>
          <View
            style={[
              styles.progressBarFill,
              { width: `${pct}%` },
            ]}
          />
        </View>

        <View style={styles.remainBox}>
          <Text style={styles.remainLabel}>Remaining tax-free headroom</Text>
          <Text
            style={[
              styles.remainVal,
              { fontVariant: ['tabular-nums'] },
            ]}
          >
            {formatINR(remainingExemption)}
          </Text>
          <Text style={styles.meterSubText}>Window closes 31 March 2027</Text>
        </View>
      </View>

      {/* ====================================================================
          MARCH RESET QUEUE — FIFO capital gains vault
          ==================================================================== */}
      <View style={styles.sectionCard}>
        <View style={styles.sectionHeadRow}>
          <View style={{ flex: 1, paddingRight: 8 }}>
            <Text style={styles.sectionTitle}>March reset queue</Text>
            <Text style={styles.sectionSub}>
              Long-term winning lots eligible for tax-free wash reset
            </Text>
          </View>
          <View style={styles.goldBadge}>
            {loading ? (
              <ActivityIndicator size="small" color={COLORS.goldDark} />
            ) : (
              <PressScale onPress={isOffline ? loadTax : undefined}>
                <Text style={styles.goldBadgeText}>
                  {lots.length} lots{isOffline ? ' · cached' : ''}
                </Text>
              </PressScale>
            )}
          </View>
        </View>

        <View style={styles.lotList}>
          {lots.map((lot, idx) => (
            <View
              key={lot.ticker}
              style={[styles.lotRow, idx !== lots.length - 1 && styles.rowBorder]}
            >
              <View style={styles.lotLeft}>
                <View style={styles.lotTickerRow}>
                  <Text
                    style={[
                      styles.lotTicker,
                      { fontVariant: ['tabular-nums'] },
                    ]}
                  >
                    {lot.ticker}
                  </Text>
                  <View style={styles.holdingBadge}>
                    <Text style={styles.holdingBadgeText}>
                      {lot.holdingPeriodDays}d
                    </Text>
                  </View>
                </View>
                <Text style={styles.lotDetail}>
                  {lot.shares} shares · buy {formatINR(lot.buyPrice)}{' '}
                  {'→'} now {formatINR(lot.currentPrice)}
                </Text>
              </View>

              <View style={styles.lotRight}>
                <Text
                  style={[
                    styles.lotGain,
                    { fontVariant: ['tabular-nums'] },
                  ]}
                >
                  +{formatINR(lot.gainINR)}
                </Text>
                <View style={styles.taxFreeBadge}>
                  <IconCheck size={9} color={COLORS.emerald} />
                  <Text style={styles.taxFreeText}>Tax-free</Text>
                </View>
              </View>
            </View>
          ))}
        </View>

        <PrimaryAction
          label="Reset qualifying lots"
          style={{ marginTop: 14 }}
          onPress={() =>
            Alert.alert(
              'Automated Basis Reset Scheduled',
              'Sikka Wealth will automatically reset qualifying lots during the March pre-close window. You will receive a confirmation email.'
            )
          }
        />
      </View>

      {/* ====================================================================
          AUDIT VAULT — SEBI & ITR compliance
          ==================================================================== */}
      <View style={styles.auditCard}>
        <View style={styles.auditTopRow}>
          <Text style={styles.auditBadge}>SEBI & ITR audit vault</Text>
          <IconTriangle size={14} color={COLORS.gold} />
        </View>
        <Text style={styles.auditTitle}>RIA co-pilot & FIFO ledger</Text>
        <Text style={styles.auditDesc}>
          Export pre-formatted Section 45(2A) capital gains statements with
          cryptographic SHA-256 compliance manifests. Hand them to your tax
          filer or RIA in 60 seconds.
        </Text>

        <GhostButton
          label="Export ITR-2 / ITR-3 pack"
          showArrow
          onPress={handleExportCA}
          style={{ marginTop: 4 }}
        />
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
    // Gold hairline accent on top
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
    fontSize: 30,
    marginVertical: 6,
  },
  meterNumbersPrimary: {
    color: COLORS.green,
  },
  meterDenom: {
    fontFamily: FONTS.serifRegular,
    fontSize: 16,
    color: COLORS.dim,
  },
  progressBarBg: {
    height: 8,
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
    marginTop: 10,
    backgroundColor: COLORS.surfaceSoft,
    borderRadius: RADIUS.sm,
    padding: 14,
    borderWidth: 1,
    borderColor: COLORS.line,
  },
  remainLabel: {
    ...TYPE.label,
    marginBottom: 4,
  },
  remainVal: {
    ...TYPE.metricSm,
    fontSize: 24,
    color: COLORS.green,
    marginBottom: 4,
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
    marginBottom: 14,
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
  lotList: {
    gap: 0,
  },
  lotRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 12,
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
    marginBottom: 3,
  },
  lotTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
  },
  holdingBadge: {
    backgroundColor: COLORS.surfaceSoft,
    paddingHorizontal: 5,
    paddingVertical: 2,
    borderRadius: 3,
  },
  holdingBadgeText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 9.5,
    color: COLORS.dim,
    letterSpacing: 0.2,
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
    marginBottom: 4,
  },
  taxFreeBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 3,
  },
  taxFreeText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9.5,
    color: COLORS.emerald,
    letterSpacing: 0.2,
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
