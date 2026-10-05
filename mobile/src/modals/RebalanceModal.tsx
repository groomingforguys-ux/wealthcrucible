import React, { useState } from 'react';
import { Alert, Modal, ScrollView, StyleSheet, Text, View } from 'react-native';
import { IconCheck, IconClose } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { MOCK_REBALANCE_PROPOSAL } from '../data/mockData';
import { COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE } from '../theme';

interface RebalanceModalProps {
  visible: boolean;
  onClose: () => void;
  onExecuted: () => void;
}

export const RebalanceModal: React.FC<RebalanceModalProps> = ({ visible, onClose, onExecuted }) => {
  const [isExecuting, setIsExecuting] = useState(false);

  const formatINR = (val: number) => {
    return '₹' + Math.round(val).toLocaleString('en-IN');
  };

  const handleConfirmRebalance = () => {
    setIsExecuting(true);
    setTimeout(() => {
      setIsExecuting(false);
      Alert.alert(
        'Rebalance Mandate Executed',
        `4 orders placed successfully via Zerodha Kite Connect.\n\nSHA-256 Audit Hash: ${MOCK_REBALANCE_PROPOSAL.sha256Hash.substring(0, 16)}...`,
        [{ text: 'Done', onPress: onExecuted }]
      );
    }, 1200);
  };

  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <View style={styles.modalOverlay}>
        <View style={styles.modalContent}>
          <View style={styles.modalHeader}>
            <View style={{ flex: 1, paddingRight: 12 }}>
              <View style={styles.tagRow}>
                <Text style={styles.tagText}>1-tap Demat consent</Text>
                <View style={styles.verifiedRow}>
                  <IconCheck size={10} color={COLORS.emerald} />
                  <Text style={styles.verifiedText}>Friction test passed</Text>
                </View>
              </View>
              <Text style={styles.modalTitle}>{MOCK_REBALANCE_PROPOSAL.basket} rebalance</Text>
            </View>
            <PressScale onPress={onClose} style={styles.closeBtn}>
              <IconClose size={13} color={COLORS.muted} />
            </PressScale>
          </View>

          <ScrollView style={styles.bodyScroll} showsVerticalScrollIndicator={false}>
            <View style={styles.frictionGateCard}>
              <Text style={styles.gateTitle}>Financial viability proof</Text>
              <Text style={styles.gateDesc}>
                This rebalance was triggered because projected multi-factor alpha exceeds round-trip NSE friction.
              </Text>

              <View style={styles.gateMetricsGrid}>
                <View style={styles.gateCol}>
                  <Text style={styles.gateLabel}>Projected alpha</Text>
                  <Text style={styles.gateAlpha}>+{formatINR(MOCK_REBALANCE_PROPOSAL.projectedAlpha)}</Text>
                </View>
                <View style={styles.gateCol}>
                  <Text style={styles.gateLabel}>STT, DP & impact</Text>
                  <Text style={styles.gateFriction}>–{formatINR(MOCK_REBALANCE_PROPOSAL.totalFriction)}</Text>
                </View>
                <View style={styles.gateCol}>
                  <Text style={styles.gateLabel}>Net added value</Text>
                  <Text style={styles.gateNet}>+{formatINR(MOCK_REBALANCE_PROPOSAL.netClientGain)}</Text>
                </View>
              </View>
            </View>

            <Text style={styles.ordersHeading}>Execution tickets (4 scrips)</Text>

            <View style={styles.ordersList}>
              {MOCK_REBALANCE_PROPOSAL.trades.map((t, idx) => {
                const isBuy = t.side === 'BUY';
                return (
                  <View key={idx} style={styles.tradeCard}>
                    <View style={styles.tradeLeft}>
                      <View style={styles.tradeSideBadgeRow}>
                        <View style={[styles.sideBadge, isBuy ? styles.buyBadge : styles.sellBadge]}>
                          <Text style={[styles.sideBadgeText, isBuy ? styles.buyText : styles.sellText]}>{t.side}</Text>
                        </View>
                        <Text style={styles.tradeTicker}>{t.ticker}</Text>
                      </View>
                      <Text style={styles.tradeReason}>{t.reason}</Text>
                    </View>

                    <View style={styles.tradeRight}>
                      <Text style={styles.tradeValue}>{formatINR(t.value)}</Text>
                      <Text style={styles.tradeQty}>
                        {t.shares} shares @ {formatINR(t.price)}
                      </Text>
                    </View>
                  </View>
                );
              })}
            </View>

            <View style={styles.cashStatusCard}>
              <View style={styles.cashRow}>
                <Text style={styles.cashLabel}>Net cash required</Text>
                <Text style={styles.cashVal}>{formatINR(MOCK_REBALANCE_PROPOSAL.cashRequired)}</Text>
              </View>
              <View style={styles.cashRow}>
                <Text style={styles.cashLabel}>Available in Zerodha Kite</Text>
                <Text style={styles.greenCashVal}>{formatINR(MOCK_REBALANCE_PROPOSAL.cashAvailableInKite)} · sufficient</Text>
              </View>
            </View>
          </ScrollView>

          <View style={styles.modalFooter}>
            <PressScale
              style={[styles.executeBtn, isExecuting && styles.executingBtn]}
              onPress={handleConfirmRebalance}
              disabled={isExecuting}
            >
              <Text style={styles.executeBtnText}>
                {isExecuting ? 'Submitting to Kite Connect…' : 'Confirm & execute in Demat'}
              </Text>
            </PressScale>
            <Text style={styles.footerLegal}>SEBI RA non-discretionary authorisation · 1-tap execution</Text>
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
    maxHeight: '90%',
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
  frictionGateCard: {
    backgroundColor: COLORS.emeraldSoft,
    borderWidth: 1,
    borderColor: COLORS.emeraldBorder,
    borderRadius: RADIUS.lg,
    padding: SPACING.md,
    marginBottom: 16,
  },
  gateTitle: {
    fontFamily: FONTS.serif,
    fontSize: 15,
    color: COLORS.emerald,
    marginBottom: 4,
  },
  gateDesc: {
    ...TYPE.body,
    fontSize: 12,
    marginBottom: 12,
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
  ordersHeading: {
    ...TYPE.section,
    marginBottom: 8,
  },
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
    fontVariant: ['tabular-nums'],
  },
  tradeQty: {
    fontFamily: FONTS.sans,
    fontSize: 10.5,
    color: COLORS.dim,
    fontVariant: ['tabular-nums'],
  },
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
    fontVariant: ['tabular-nums'],
  },
  greenCashVal: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 11.5,
    color: COLORS.emerald,
    fontVariant: ['tabular-nums'],
  },
  modalFooter: {
    paddingHorizontal: SPACING.md,
    paddingTop: 8,
    gap: 8,
  },
  executeBtn: {
    ...PILL_BTN,
    backgroundColor: COLORS.green,
    paddingVertical: 14,
  },
  executingBtn: {
    opacity: 0.7,
  },
  executeBtnText: {
    ...TYPE.button,
    fontSize: 14,
  },
  footerLegal: {
    fontFamily: FONTS.sans,
    fontSize: 10,
    color: COLORS.dim,
    textAlign: 'center',
  },
});
