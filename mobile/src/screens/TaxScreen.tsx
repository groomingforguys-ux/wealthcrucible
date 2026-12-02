import React, { useMemo, useRef, useState } from 'react';
import {
  Alert,
  Animated,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import Svg, { Circle } from 'react-native-svg';
import {
  CollapsibleNavBar,
  IconCheck,
  IconDownload,
  IconShield,
  MoneyText,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { CARD_SHADOW, TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { TaxHarvestLot } from '../types';
import { formatINR } from '../utils/format';
import { triggerSelectionHaptic, triggerSuccessHaptic } from '../utils/haptics';

interface AuditDoc {
  id: string;
  title: string;
  subtitle: string;
  format: string;
}

const AUDIT_DOCS: AuditDoc[] = [
  {
    id: 'fifo-csv',
    title: 'FY 2025–26 Capital Gains (FIFO CSV)',
    subtitle: 'Lot-wise CDSL buy/sell ledger for ITR-2 / ITR-3',
    format: 'CSV · 142 KB',
  },
  {
    id: 'harvest-pdf',
    title: 'Tax-Harvest Summary (PDF)',
    subtitle: 'Sec 112A realized resets, STT & brokerage schedule',
    format: 'PDF · 310 KB',
  },
];

const RING_SIZE = 92;
const RING_STROKE = 9;
const RING_RADIUS = (RING_SIZE - RING_STROKE) / 2;
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;

export const TaxScreen: React.FC = () => {
  const {
    taxLots,
    ltcgUsedINR,
    ltcgAnnualLimitINR,
    harvestTaxLot,
    holdings,
    isPrivacyMode,
  } = useWealth();

  const [confirmingLotId, setConfirmingLotId] = useState<string | null>(null);
  const [exportedDocs, setExportedDocs] = useState<Record<string, boolean>>({});

  const remainingExemptionINR = Math.max(0, ltcgAnnualLimitINR - ltcgUsedINR);
  const progressRatio = Math.min(1, ltcgUsedINR / ltcgAnnualLimitINR);
  const strokeDashoffset = RING_CIRCUMFERENCE * (1 - progressRatio);
  const progressPct = Math.round(progressRatio * 100);

  const { unrealizedLtcgINR, unrealizedStcgINR } = useMemo(() => {
    let ltcg = 0;
    let stcg = 0;
    for (const h of holdings) {
      const totalGain = Math.max(0, (h.currentPrice - h.avgBuyPrice) * h.shares);
      ltcg += totalGain * (h.ltcgPct / 100);
      stcg += totalGain * (h.stcgPct / 100);
    }
    return {
      unrealizedLtcgINR: Math.round(ltcg),
      unrealizedStcgINR: Math.round(stcg),
    };
  }, [holdings]);

  const handleRequestHarvest = (lot: TaxHarvestLot) => {
    if (lot.harvested) return;
    triggerSelectionHaptic();
    setConfirmingLotId((prev) => (prev === lot.id ? null : lot.id));
  };

  const handleConfirmHarvest = (lot: TaxHarvestLot) => {
    harvestTaxLot(lot.id);
    setConfirmingLotId(null);
    triggerSuccessHaptic();
  };

  const handleExportDoc = (doc: AuditDoc) => {
    triggerSelectionHaptic();
    setExportedDocs((prev) => ({ ...prev, [doc.id]: true }));
    if (Platform.OS !== 'web') {
      Alert.alert(
        'Statement Prepared',
        `${doc.title} is ready for download and CA sharing.`
      );
    }
  };

  const eligibleCount = taxLots.filter((l) => !l.harvested).length;
  const scrollY = useRef(new Animated.Value(0)).current;

  return (
    <View style={styles.screen}>
      <CollapsibleNavBar scrollY={scrollY} title="Tax & Audit" />
      <Animated.ScrollView
        style={styles.screen}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
        scrollEventThrottle={16}
        onScroll={Animated.event(
          [{ nativeEvent: { contentOffset: { y: scrollY } } }],
          { useNativeDriver: true }
        )}
      >
      {/* Top Header */}
      <View style={styles.header}>
        <Text style={TYPOGRAPHY.screenTitle}>Tax & Audit</Text>
        <Text style={styles.subtitle}>FY 2025–26 · Direct CDSL FIFO ledger</Text>
      </View>

      {/* FY Section 112A Progress Card */}
      <SurfaceCard style={styles.sectionCard}>
        <View style={styles.cardTopRow}>
          <View style={styles.cardTitleGroup}>
            <Text style={TYPOGRAPHY.cardTitle}>Section 112A Exemption</Text>
            <Text style={styles.cardCaption}>
              Annual tax-free LTCG allowance
            </Text>
          </View>
          <StatusPill label="FY 2025–26" tone="neutral" />
        </View>

        <View style={styles.ringRow}>
          <View style={styles.ringWrap}>
            <Svg width={RING_SIZE} height={RING_SIZE}>
              <Circle
                cx={RING_SIZE / 2}
                cy={RING_SIZE / 2}
                r={RING_RADIUS}
                stroke={TOKENS.colors.groupedFill}
                strokeWidth={RING_STROKE}
                fill="none"
              />
              <Circle
                cx={RING_SIZE / 2}
                cy={RING_SIZE / 2}
                r={RING_RADIUS}
                stroke={TOKENS.colors.emerald}
                strokeWidth={RING_STROKE}
                strokeDasharray={`${RING_CIRCUMFERENCE} ${RING_CIRCUMFERENCE}`}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                fill="none"
                rotation={-90}
                origin={`${RING_SIZE / 2}, ${RING_SIZE / 2}`}
              />
            </Svg>
            <View style={styles.ringCenter}>
              <Text style={styles.ringPct}>{progressPct}%</Text>
              <Text style={styles.ringPctLabel}>Used</Text>
            </View>
          </View>

          <View style={styles.ringMetrics}>
            <View style={styles.metricBlock}>
              <Text style={styles.metricLabel}>Used this FY</Text>
              <View style={styles.metricValueRow}>
                <MoneyText amount={ltcgUsedINR} style={styles.metricPrimary} />
                <Text style={styles.metricLimit}>
                  {' / '}
                  {isPrivacyMode ? '••••••' : formatINR(ltcgAnnualLimitINR)}
                </Text>
              </View>
            </View>

            <View style={styles.remainingPill}>
              <MoneyText
                amount={remainingExemptionINR}
                style={styles.remainingValue}
              />
              <Text style={styles.remainingLabel}> remaining tax-free</Text>
            </View>
          </View>
        </View>
      </SurfaceCard>

      {/* Wealthfront-style Net Tax Alpha Offset */}
      <SurfaceCard variant="dark" padding={16} style={styles.sectionCard}>
        <View style={styles.offsetTopRow}>
          <Text style={styles.offsetEyebrow}>NET TAX ALPHA · FY 2025–26</Text>
          <StatusPill
            label={`${Math.round((ltcgUsedINR * 0.125) / 148)}× friction`}
            tone="dark"
          />
        </View>
        <View style={styles.offsetValueRow}>
          <MoneyText
            amount={Math.round(ltcgUsedINR * 0.125)}
            darkSurface
            style={styles.offsetValue}
          />
          <Text style={styles.offsetSub}> saved in LTCG tax vs. ₹148 est. STT</Text>
        </View>
      </SurfaceCard>

      {/* Actionable Harvest Queue */}
      <View style={styles.sectionHeaderRow}>
        <Text style={TYPOGRAPHY.sectionTitle}>Harvest Queue</Text>
        <StatusPill
          label={eligibleCount > 0 ? `${eligibleCount} Eligible >365d` : 'All Harvested'}
          tone={eligibleCount > 0 ? 'emerald' : 'neutral'}
        />
      </View>

      <SurfaceCard padding={0} style={styles.listCard}>
        {taxLots.map((lot, idx) => {
          const isLast = idx === taxLots.length - 1;
          const isConfirming = confirmingLotId === lot.id && !lot.harvested;

          return (
            <View
              key={lot.id}
              style={[styles.lotRow, !isLast && styles.rowDivider]}
            >
              <View style={styles.lotTop}>
                <View style={styles.lotIdentity}>
                  <Text style={styles.lotTicker}>{lot.ticker}</Text>
                  <Text style={styles.lotMeta}>
                    Held {lot.heldDays}d · {lot.shares} sh
                  </Text>
                </View>

                {lot.harvested ? (
                  <StatusPill label="Harvested" tone="emerald" />
                ) : (
                  <Pressable
                    onPress={() => handleRequestHarvest(lot)}
                    style={({ pressed }) => [
                      styles.harvestBtn,
                      pressed && styles.btnPressed,
                    ]}
                  >
                    <Text style={styles.harvestBtnText}>Harvest</Text>
                  </Pressable>
                )}
              </View>

              <View style={styles.lotMetricsRow}>
                <View style={styles.lotMetricCol}>
                  <Text style={styles.lotMetricLabel}>Gain</Text>
                  <MoneyText amount={lot.gainINR} style={styles.lotMetricVal} />
                </View>
                <View style={styles.lotMetricCol}>
                  <Text style={styles.lotMetricLabel}>Tax Saved</Text>
                  <MoneyText
                    amount={lot.taxSavedINR}
                    style={[styles.lotMetricVal, styles.emeraldText]}
                  />
                </View>
                <View style={[styles.lotMetricCol, styles.lotMetricRight]}>
                  <Text style={styles.lotMetricLabel}>Est. STT</Text>
                  <MoneyText amount={lot.estSttINR} style={styles.lotMetricVal} />
                </View>
              </View>

              {isConfirming && (
                <View style={styles.confirmBox}>
                  <Text style={styles.confirmText}>
                    Reset cost basis via CDSL · Saves{' '}
                    {isPrivacyMode ? '••••••' : formatINR(lot.taxSavedINR)} (STT{' '}
                    {isPrivacyMode ? '••' : formatINR(lot.estSttINR)})
                  </Text>
                  <View style={styles.confirmActions}>
                    <Pressable
                      onPress={() => setConfirmingLotId(null)}
                      style={({ pressed }) => [
                        styles.cancelPill,
                        pressed && styles.btnPressed,
                      ]}
                    >
                      <Text style={styles.cancelPillText}>Cancel</Text>
                    </Pressable>
                    <Pressable
                      onPress={() => handleConfirmHarvest(lot)}
                      style={({ pressed }) => [
                        styles.confirmPill,
                        pressed && styles.btnPressed,
                      ]}
                    >
                      <Text style={styles.confirmPillText}>Confirm Harvest</Text>
                    </Pressable>
                  </View>
                </View>
              )}
            </View>
          );
        })}
      </SurfaceCard>

      {/* Unrealized Gains Split */}
      <View style={styles.sectionHeaderRow}>
        <Text style={TYPOGRAPHY.sectionTitle}>Unrealized Gains Split</Text>
      </View>

      <View style={styles.splitRow}>
        <SurfaceCard style={styles.splitCard} padding={16}>
          <View style={styles.splitTagRow}>
            <Text style={styles.splitHeading}>Long-Term</Text>
            <Text style={styles.splitBadge}>&gt;365d</Text>
          </View>
          <MoneyText amount={unrealizedLtcgINR} style={styles.splitAmount} />
          <Text style={styles.splitRate}>12.5% above ₹1.25L</Text>
        </SurfaceCard>

        <SurfaceCard style={styles.splitCard} padding={16}>
          <View style={styles.splitTagRow}>
            <Text style={styles.splitHeading}>Short-Term</Text>
            <Text style={styles.splitBadge}>&lt;365d</Text>
          </View>
          <MoneyText amount={unrealizedStcgINR} style={styles.splitAmount} />
          <Text style={styles.splitRate}>20% flat STCG</Text>
        </SurfaceCard>
      </View>

      {/* ITR-2 / ITR-3 Audit Vault */}
      <View style={styles.sectionHeaderRow}>
        <Text style={TYPOGRAPHY.sectionTitle}>ITR-2 / ITR-3 Audit Vault</Text>
        <IconShield size={16} color={TOKENS.colors.emerald} />
      </View>

      <SurfaceCard padding={0} style={styles.listCard}>
        {AUDIT_DOCS.map((doc, idx) => {
          const isLast = idx === AUDIT_DOCS.length - 1;
          const isExported = !!exportedDocs[doc.id];

          return (
            <Pressable
              key={doc.id}
              onPress={() => handleExportDoc(doc)}
              style={({ pressed }) => [
                styles.docRow,
                !isLast && styles.rowDivider,
                pressed && styles.docRowPressed,
              ]}
            >
              <View style={styles.docTextWrap}>
                <Text style={styles.docTitle}>{doc.title}</Text>
                <Text style={styles.docSubtitle}>{doc.subtitle}</Text>
                <Text style={styles.docFormat}>{doc.format}</Text>
              </View>

              {isExported ? (
                <View style={styles.exportedBadge}>
                  <IconCheck size={14} color={TOKENS.colors.emerald} />
                  <Text style={styles.exportedText}>Exported</Text>
                </View>
              ) : (
                <View style={styles.downloadBtn}>
                  <IconDownload size={16} color={TOKENS.colors.textPrimary} />
                </View>
              )}
            </Pressable>
          );
        })}
      </SurfaceCard>
      </Animated.ScrollView>
    </View>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
  },
  content: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 16,
    paddingBottom: 136,
  },
  header: {
    marginBottom: 18,
  },
  subtitle: {
    marginTop: 4,
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  sectionCard: {
    marginBottom: 22,
  },
  cardTopRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    marginBottom: 16,
  },
  cardTitleGroup: {
    flex: 1,
    paddingRight: 10,
  },
  cardCaption: {
    marginTop: 2,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  ringRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  ringWrap: {
    width: RING_SIZE,
    height: RING_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 16,
  },
  ringCenter: {
    position: 'absolute',
    alignItems: 'center',
    justifyContent: 'center',
  },
  ringPct: {
    fontSize: 18,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  ringPctLabel: {
    fontSize: 10,
    fontWeight: '600',
    color: TOKENS.colors.textTertiary,
  },
  ringMetrics: {
    flex: 1,
    justifyContent: 'center',
  },
  metricBlock: {
    marginBottom: 10,
  },
  metricLabel: {
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    marginBottom: 2,
  },
  metricValueRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    flexWrap: 'wrap',
  },
  metricPrimary: {
    fontSize: 20,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    letterSpacing: -0.4,
    ...TABULAR_NUMS,
  },
  metricLimit: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  remainingPill: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    backgroundColor: TOKENS.colors.emeraldSoft,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: TOKENS.radius.sm,
    alignSelf: 'flex-start',
  },
  remainingValue: {
    fontSize: 13,
    fontWeight: '700',
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  remainingLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  sectionHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 10,
  },
  listCard: {
    marginBottom: 22,
    overflow: 'hidden',
  },
  rowDivider: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  lotRow: {
    padding: 16,
  },
  lotTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  lotIdentity: {
    flex: 1,
    paddingRight: 10,
  },
  lotTicker: {
    fontSize: 15,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    letterSpacing: -0.2,
  },
  lotMeta: {
    marginTop: 2,
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  harvestBtn: {
    backgroundColor: TOKENS.colors.darkCard,
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: TOKENS.radius.pill,
  },
  harvestBtnText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.chartreuse,
  },
  btnPressed: {
    transform: [{ scale: 0.98 }],
    opacity: 0.85,
  },
  lotMetricsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.sm,
    paddingHorizontal: 12,
    paddingVertical: 9,
  },
  lotMetricCol: {
    flex: 1,
  },
  lotMetricRight: {
    alignItems: 'flex-end',
  },
  lotMetricLabel: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    marginBottom: 2,
  },
  lotMetricVal: {
    fontSize: 13,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  emeraldText: {
    color: TOKENS.colors.emerald,
  },
  confirmBox: {
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
  confirmText: {
    fontSize: 12,
    lineHeight: 17,
    color: TOKENS.colors.textSecondary,
    marginBottom: 10,
    ...TABULAR_NUMS,
  },
  confirmActions: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 8,
  },
  cancelPill: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  cancelPillText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  confirmPill: {
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.emerald,
  },
  confirmPillText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  splitRow: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 22,
  },
  splitCard: {
    flex: 1,
    ...CARD_SHADOW,
  },
  splitTagRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  splitHeading: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  splitBadge: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  splitAmount: {
    fontSize: 20,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    letterSpacing: -0.4,
    marginBottom: 4,
    ...TABULAR_NUMS,
  },
  splitRate: {
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  docRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 16,
  },
  docRowPressed: {
    backgroundColor: TOKENS.colors.groupedFill,
  },
  docTextWrap: {
    flex: 1,
    paddingRight: 12,
  },
  docTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    marginBottom: 2,
  },
  docSubtitle: {
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
    marginBottom: 4,
  },
  docFormat: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  downloadBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  exportedBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: TOKENS.colors.emeraldSoft,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: TOKENS.radius.pill,
  },
  exportedText: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  offsetTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  offsetEyebrow: {
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.9,
    color: TOKENS.colors.chartreuse,
  },
  offsetValueRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    flexWrap: 'wrap',
  },
  offsetValue: {
    fontSize: 20,
    fontWeight: '700',
    color: TOKENS.colors.textInverse,
    ...TABULAR_NUMS,
  },
  offsetSub: {
    fontSize: 12,
    color: TOKENS.colors.textInverseMuted,
    ...TABULAR_NUMS,
  },
});
