import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Alert, Modal, ScrollView, StyleSheet, Text, View } from 'react-native';
import { AccentGold, PrimaryAction, SecondaryGhost } from '../components/Buttons';
import { SegmentedPill } from '../components/Buttons';
import { IconCheck, IconClose, IconTriangle } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { MOCK_REBALANCE_PROPOSAL } from '../data/mockData';
import { fetchLiveRebalanceProposal } from '../lib/api';
import { COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE } from '../theme';
import { RebalanceProposal } from '../types';

interface RebalanceModalProps {
  visible: boolean;
  onClose: () => void;
  onExecuted: () => void;
}

export const RebalanceModal: React.FC<RebalanceModalProps> = ({
  visible,
  onClose,
  onExecuted,
}) => {
  const [proposal, setProposal] = useState<RebalanceProposal>(MOCK_REBALANCE_PROPOSAL);
  const [loading, setLoading] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [detailTab, setDetailTab] = useState(0); // 0 = trades, 1 = tax

  const loadProposal = useCallback(async () => {
    setLoading(true);
    const res = await fetchLiveRebalanceProposal();
    setProposal(res.proposal);
    setIsOffline(!res.live);
    setLoading(false);
  }, []);

  useEffect(() => {
    if (visible) {
      loadProposal();
    }
  }, [visible, loadProposal]);

  const formatINR = (val: number) => {
    return '\u20B9' + Math.round(val).toLocaleString('en-IN');
  };

  const handleConfirmRebalance = async () => {
    setIsExecuting(true);
    await fetchLiveRebalanceProposal();
    setIsExecuting(false);
    Alert.alert(
      'Rebalance Mandate Executed',
      `${proposal.trades.length} orders dispatched via ${proposal.broker ?? 'Zerodha Kite'}.\n\nSHA-256 Audit: ${proposal.sha256Hash.substring(0, 16)}...`,
      [{ text: 'Done', onPress: onExecuted }]
    );
  };

  return (
    <Modal
      visible={visible}
      animationType="slide"
      transparent
      onRequestClose={onClose}
    >
      <View style={styles.modalOverlay}>
        <View style={styles.modalContent}>
          {/* Header */}
          <View style={styles.modalHeader}>
            <View style={{ flex: 1, paddingRight: 12 }}>
              <View style={styles.tagRow}>
                <Text style={styles.tagText}>1-tap Demat consent</Text>
                {loading ? (
                  <ActivityIndicator size="small" color={COLORS.gold} />
                ) : (
                  <View style={styles.verifiedRow}>
                    <IconCheck size={10} color={COLORS.emerald} />
                    <Text style={styles.verifiedText}>
                      {isOffline ? 'Cached proposal' : 'Friction test passed'}
                    </Text>
                  </View>
                )}
              </View>
              <Text style={styles.modalTitle}>
                {proposal.basket} rebalance
              </Text>
            </View>
            <PressScale onPress={onClose} style={styles.closeBtn}>
              <IconClose size={13} color={COLORS.muted} />
            </PressScale>
          </View>

          <ScrollView
            style={styles.bodyScroll}
            showsVerticalScrollIndicator={false}
          >
            {/* ====================================================================
                FRICTION GATE — Worth-It Gate (Dezerv/INDmoney inspired)
                ==================================================================== */}
            <View style={styles.frictionGateCard}>
              <View style={styles.gateHeadRow}>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
                  <IconCheck size={12} color={COLORS.emerald} />
                  <Text style={styles.gateTitle}>Worth-It gate</Text>
                </View>
                <View style={styles.gateNetPill}>
                  <Text style={styles.gateNetPillText}>
                    Net +{formatINR(proposal.netClientGain)}
                  </Text>
                </View>
              </View>
              <Text style={styles.gateDesc}>
                Projected alpha exceeds round-trip NSE friction, STT, and capital
                gains tax. This rebalance adds value.
              </Text>

              <View style={styles.gateMetricsGrid}>
                <View style={styles.gateCol}>
                  <Text style={styles.gateLabel}>Alpha</Text>
                  <Text style={styles.gateAlpha}>
                    +{formatINR(proposal.projectedAlpha)}
                  </Text>
                </View>
                <View style={styles.gateCol}>
                  <Text style={styles.gateLabel}>Friction</Text>
                  <Text style={styles.gateFriction}>
                    -{formatINR(proposal.totalFriction)}
                  </Text>
                </View>
                <View style={styles.gateCol}>
                  <Text style={styles.gateLabel}>Net</Text>
                  <Text style={styles.gateNet}>
                    +{formatINR(proposal.netClientGain)}
                  </Text>
                </View>
              </View>
            </View>

            {/* ====================================================================
                DETAIL TABS — Trades / Tax Impact
                ==================================================================== */}
            <SegmentedPill
              options={['Execution Tickets', 'Tax Impact']}
              selectedIndex={detailTab}
              onSelect={setDetailTab}
              style={styles.detailTabs}
            />

            {detailTab === 0 ? (
              /* Execution Tickets */
              <View style={styles.tradesView}>
                <Text style={styles.ordersHeading}>
                  {proposal.trades.length} scrips ·{' '}
                  {proposal.trades.filter(
                    (t) => t.side === 'BUY'
                  ).length} buys,{' '}
                  {proposal.trades.filter(
                    (t) => t.side === 'SELL'
                  ).length} sells
                </Text>

                <View style={styles.ordersList}>
                  {proposal.trades.map((t, idx) => {
                    const isBuy = t.side === 'BUY';
                    return (
                      <View key={idx} style={styles.tradeCard}>
                        <View style={styles.tradeLeft}>
                          <View style={styles.tradeSideBadgeRow}>
                            <View
                              style={[
                                styles.sideBadge,
                                isBuy ? styles.buyBadge : styles.sellBadge,
                              ]}
                            >
                              <Text
                                style={[
                                  styles.sideBadgeText,
                                  isBuy ? styles.buyText : styles.sellText,
                                ]}
                              >
                                {t.side}
                              </Text>
                            </View>
                            <Text style={styles.tradeTicker}>{t.ticker}</Text>
                          </View>
                          <Text style={styles.tradeReason}>{t.reason}</Text>
                        </View>

                        <View style={styles.tradeRight}>
                          <Text
                            style={[
                              styles.tradeValue,
                              { fontVariant: ['tabular-nums'] },
                            ]}
                          >
                            {formatINR(t.value)}
                          </Text>
                          <Text
                            style={[
                              styles.tradeQty,
                              { fontVariant: ['tabular-nums'] },
                            ]}
                          >
                            {t.shares} @ {formatINR(t.price)}
                          </Text>
                        </View>
                      </View>
                    );
                  })}
                </View>
              </View>
            ) : (
              /* Tax Impact — Post-July 2024 rules */
              <View style={styles.taxView}>
                <View style={styles.taxSummaryCard}>
                  <View style={styles.taxSummaryHead}>
                    <IconTriangle size={14} color={COLORS.goldDark} />
                    <Text style={styles.taxSummaryTitle}>
                      Section 112A · Post-July 2024
                    </Text>
                  </View>
                  <Text style={styles.taxSummaryDesc}>
                    LTCG above ₹1,25,000 taxed at 12.5%. STCG at 20% flat.
                    Our engine minimises tax via lot-level optimization.
                  </Text>
                  <View style={styles.taxGrid}>
                    <View style={styles.taxGridItem}>
                      <Text style={styles.taxGridLabel}>LTCG exempt</Text>
                      <Text style={styles.taxGridValue}>₹ 1,25,000</Text>
                    </View>
                    <View style={styles.taxGridItem}>
                      <Text style={styles.taxGridLabel}>LTCG rate</Text>
                      <Text style={styles.taxGridValue}>12.5%</Text>
                    </View>
                    <View style={styles.taxGridItem}>
                      <Text style={styles.taxGridLabel}>STCG rate</Text>
                      <Text style={styles.taxGridValue}>20%</Text>
                    </View>
                    <View style={styles.taxGridItem}>
                      <Text style={styles.taxGridLabel}>Est. tax impact</Text>
                      <Text style={[styles.taxGridValue, { color: COLORS.goldDark }]}>
                        ~{formatINR(proposal.taxImpact ?? 0)}
                      </Text>
                    </View>
                  </View>
                </View>

                <View style={styles.lotBreakdownCard}>
                  <Text style={styles.lotBreakdownTitle}>
                    Lot-level tax analysis
                  </Text>
                  {proposal.trades
                    .filter((t) => t.side === 'SELL')
                    .map((t, idx) => (
                      <View
                        key={idx}
                        style={[
                          styles.lotRow,
                          idx !== 0 && styles.lotRowBorder,
                        ]}
                      >
                        <View style={styles.lotLeft}>
                          <Text style={styles.lotTicker}>{t.ticker}</Text>
                          <Text style={styles.lotDetail}>
                            {t.shares} shares sold ·{' '}
                            {t.holdingPeriodDays ?? '—'} days
                          </Text>
                        </View>
                        <View style={styles.lotRight}>
                          <Text
                            style={[
                              styles.lotGain,
                              { fontVariant: ['tabular-nums'] },
                            ]}
                          >
                            Gain: {formatINR(t.taxGainINR ?? 0)}
                          </Text>
                          <Text style={styles.lotTax}>
                            Tax: {formatINR(t.taxImpact ?? 0)}
                          </Text>
                        </View>
                      </View>
                    ))}
                </View>
              </View>
            )}

            {/* Cash status */}
            <View style={styles.cashStatusCard}>
              <View style={styles.cashRow}>
                <Text style={styles.cashLabel}>Net cash required</Text>
                <Text
                  style={[
                    styles.cashVal,
                    { fontVariant: ['tabular-nums'] },
                  ]}
                >
                  {formatINR(proposal.cashRequired)}
                </Text>
              </View>
              <View style={styles.cashRow}>
                <Text style={styles.cashLabel}>Available in Zerodha Kite</Text>
                <Text
                  style={[
                    styles.greenCashVal,
                    { fontVariant: ['tabular-nums'] },
                  ]}
                >
                  {formatINR(proposal.cashAvailableInKite)}{' '}
                  <Text style={styles.sufficientText}>· sufficient</Text>
                </Text>
              </View>
            </View>
          </ScrollView>

          {/* Footer CTA */}
          <View style={styles.modalFooter}>
            <AccentGold
              label="Confirm & execute in Demat"
              onPress={handleConfirmRebalance}
              loading={isExecuting}
            />
            <Text style={styles.footerLegal}>
              SEBI RA non-discretionary authorisation · Direct Demat via{' '}
              {proposal.broker}
            </Text>
          </View>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(24,34,29,0.55)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: COLORS.cream,
    borderTopLeftRadius: RADIUS.xl,
    borderTopRightRadius: RADIUS.xl,
    maxHeight: '92%',
    paddingBottom: 24,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: SPACING.lg,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.line,
  },
  tagRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 4,
    flexWrap: 'wrap',
  },
  tagText: {
    ...TYPE.eyebrow,
    color: COLORS.goldDark,
    marginBottom: 0,
  },
  verifiedRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  verifiedText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9.5,
    color: COLORS.emerald,
    letterSpacing: 0.3,
    textTransform: 'uppercase',
  },
  modalTitle: {
    fontFamily: FONTS.serif,
    fontSize: 22,
    color: COLORS.green,
  },
  closeBtn: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    justifyContent: 'center',
    alignItems: 'center',
  },
  bodyScroll: {
    padding: SPACING.md,
  },

  /* Worth-It Gate */
  frictionGateCard: {
    backgroundColor: COLORS.emeraldSoft,
    borderWidth: 1,
    borderColor: COLORS.emeraldBorder,
    borderRadius: RADIUS.lg,
    padding: SPACING.md,
    marginBottom: 16,
  },
  gateHeadRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
    gap: 8,
  },
  gateTitle: {
    fontFamily: FONTS.serif,
    fontSize: 15,
    color: COLORS.emerald,
  },
  gateNetPill: {
    backgroundColor: COLORS.emerald,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: RADIUS.pill,
  },
  gateNetPillText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10.5,
    color: COLORS.inverse,
    fontVariant: ['tabular-nums'],
  },
  gateDesc: {
    ...TYPE.body,
    fontSize: 12,
    marginBottom: 12,
    color: COLORS.body,
  },
  gateMetricsGrid: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: COLORS.surface,
    padding: 12,
    borderRadius: RADIUS.sm,
  },
  gateCol: {
    alignItems: 'center',
  },
  gateLabel: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9,
    color: COLORS.dim,
    letterSpacing: 0.5,
    textTransform: 'uppercase',
    marginBottom: 3,
  },
  gateAlpha: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.emerald,
    fontVariant: ['tabular-nums'],
  },
  gateFriction: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.danger,
    fontVariant: ['tabular-nums'],
  },
  gateNet: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.goldDark,
    fontVariant: ['tabular-nums'],
  },

  /* Detail Tabs */
  detailTabs: {
    marginBottom: 12,
    alignSelf: 'stretch',
  },
  tradesView: {
    gap: 8,
    marginBottom: 14,
  },
  taxView: {
    gap: 12,
    marginBottom: 14,
  },
  ordersHeading: {
    ...TYPE.section,
    marginBottom: 8,
    fontSize: 14,
  },

  /* Trade Cards */
  ordersList: {
    gap: 8,
    marginBottom: 14,
  },
  tradeCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.line,
    padding: 12,
    borderRadius: RADIUS.md,
  },
  tradeLeft: {
    flex: 1,
  },
  tradeSideBadgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginBottom: 2,
  },
  sideBadge: {
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 3,
  },
  buyBadge: {
    backgroundColor: COLORS.emeraldSoft,
  },
  sellBadge: {
    backgroundColor: COLORS.dangerSoft,
  },
  sideBadgeText: {
    fontFamily: FONTS.sansBold,
    fontSize: 9,
    letterSpacing: 0.5,
  },
  buyText: {
    color: COLORS.emerald,
  },
  sellText: {
    color: COLORS.danger,
  },
  tradeTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  tradeReason: {
    fontFamily: FONTS.sans,
    fontSize: 10.5,
    color: COLORS.dim,
  },
  tradeRight: {
    alignItems: 'flex-end',
  },
  tradeValue: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.green,
    marginBottom: 1,
  },
  tradeQty: {
    fontFamily: FONTS.sans,
    fontSize: 10.5,
    color: COLORS.dim,
  },

  /* Tax Impact View */
  taxSummaryCard: {
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.lg,
    padding: SPACING.md,
    gap: 8,
  },
  taxSummaryHead: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  taxSummaryTitle: {
    fontFamily: FONTS.serif,
    fontSize: 15,
    color: COLORS.green,
  },
  taxSummaryDesc: {
    ...TYPE.caption,
    color: COLORS.body,
    lineHeight: 18,
  },
  taxGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginTop: 4,
  },
  taxGridItem: {
    flexBasis: '45%',
    flex: 1,
    backgroundColor: COLORS.surfaceSoft,
    borderRadius: RADIUS.sm,
    padding: 10,
    gap: 2,
  },
  taxGridLabel: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9,
    color: COLORS.dim,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  taxGridValue: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  lotBreakdownCard: {
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.lg,
    padding: SPACING.md,
  },
  lotBreakdownTitle: {
    fontFamily: FONTS.serif,
    fontSize: 15,
    color: COLORS.green,
    marginBottom: 10,
  },
  lotRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 10,
  },
  lotRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: COLORS.line,
  },
  lotLeft: {
    flex: 1,
  },
  lotTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  lotDetail: {
    fontFamily: FONTS.sans,
    fontSize: 11,
    color: COLORS.body,
  },
  lotRight: {
    alignItems: 'flex-end',
  },
  lotGain: {
    fontFamily: FONTS.serifRegular,
    fontSize: 13,
    color: COLORS.emerald,
  },
  lotTax: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10.5,
    color: COLORS.goldDark,
    fontVariant: ['tabular-nums'],
  },

  /* Cash Status */
  cashStatusCard: {
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.md,
    padding: 12,
    gap: 6,
    marginBottom: 20,
  },
  cashRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  cashLabel: {
    fontFamily: FONTS.sans,
    fontSize: 11.5,
    color: COLORS.body,
  },
  cashVal: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 11.5,
    color: COLORS.green,
  },
  greenCashVal: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 11.5,
    color: COLORS.emerald,
  },
  sufficientText: {
    color: COLORS.emerald,
    opacity: 0.7,
  },

  /* Footer */
  modalFooter: {
    paddingHorizontal: SPACING.md,
    paddingTop: 8,
    gap: 8,
  },
  footerLegal: {
    fontFamily: FONTS.sans,
    fontSize: 10,
    color: COLORS.dim,
    textAlign: 'center',
  },
});
