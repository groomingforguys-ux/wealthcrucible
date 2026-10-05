import React, { useState } from 'react';
import { Modal, ScrollView, StyleSheet, Text, View } from 'react-native';
import { IconClose, IconLock } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { CARD, COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE } from '../theme';

interface DiscoveryModalProps {
  visible: boolean;
  onClose: () => void;
  onMandateAssigned: (mandateName: string) => void;
}

export const DiscoveryModal: React.FC<DiscoveryModalProps> = ({ visible, onClose, onMandateAssigned }) => {
  const [step, setStep] = useState(1);
  const [horizon, setHorizon] = useState('3_5Y');
  const [drawdownReflex, setDrawdownReflex] = useState<'PRESERVE' | 'DISCIPLINED' | 'MOMENTUM'>('DISCIPLINED');
  const [philosophy, setPhilosophy] = useState<'SHIELD' | 'CORE' | 'EDGE'>('CORE');
  const [assignedResult, setAssignedResult] = useState<{
    mandate: string;
    type: 'Conservative (Volatility Reduction)' | 'Momentum (Growth Focus)';
    rationale: string;
  } | null>(null);

  const resetAndClose = () => {
    onClose();
    setStep(1);
    setAssignedResult(null);
  };

  const handleCalculateMandate = () => {
    let mandate = 'Sapt CORE';
    let type: 'Conservative (Volatility Reduction)' | 'Momentum (Growth Focus)' = 'Conservative (Volatility Reduction)';
    let rationale = '';

    if (drawdownReflex === 'PRESERVE' || philosophy === 'SHIELD') {
      mandate = 'Sapt SHIELD';
      type = 'Conservative (Volatility Reduction)';
      rationale =
        'Configured for strict 8% single-stock caps, 30-day cadence, and heavy quadratic risk penalty to suppress portfolio volatility.';
    } else if (drawdownReflex === 'MOMENTUM' || philosophy === 'EDGE') {
      mandate = 'Sapt EDGE';
      type = 'Momentum (Growth Focus)';
      rationale =
        'Configured with 14-day cadence, cross-sectional momentum tilt (exp(0.25 × z_mom)), and 15% single-stock ceiling to compound market leaders.';
    } else {
      mandate = 'Sapt CORE';
      type = 'Conservative (Volatility Reduction)';
      rationale = 'Balanced institutional multi-factor compounder with 15-stock diversification and monthly cost-basis harvesting.';
    }

    setAssignedResult({ mandate, type, rationale });
    setStep(4);
  };

  const handleApply = () => {
    if (assignedResult) {
      onMandateAssigned(assignedResult.mandate);
    }
    resetAndClose();
  };

  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={resetAndClose}>
      <View style={styles.modalOverlay}>
        <View style={styles.modalContent}>
          <View style={styles.modalHeader}>
            <View>
              <Text style={styles.tagText}>SEBI suitability & intent discovery</Text>
              <Text style={styles.modalTitle}>Conversational AI mandate</Text>
            </View>
            <PressScale onPress={resetAndClose} style={styles.closeBtn}>
              <IconClose size={13} color={COLORS.muted} />
            </PressScale>
          </View>

          <ScrollView style={styles.bodyScroll} showsVerticalScrollIndicator={false}>
            {step === 1 && (
              <View style={styles.stepWrap}>
                <Text style={styles.questionNum}>Question 1 of 3</Text>
                <Text style={styles.questionTitle}>What is your primary investment horizon?</Text>
                <Text style={styles.questionSub}>This anchors our risk-aversion penalty and trading cadence.</Text>

                <View style={styles.optionsList}>
                  {[
                    { id: '<1Y', title: '< 1 year', sub: 'Tactical preservation, high cash sweep' },
                    { id: '1_3Y', title: '1 to 3 years', sub: 'Conservative capital shielding & yield' },
                    { id: '3_5Y', title: '3 to 5 years', sub: 'Multi-factor balanced compounding' },
                    { id: '5Y_PLUS', title: '5+ years', sub: 'Unconstrained alpha & momentum compounding' },
                  ].map((opt) => (
                    <PressScale
                      key={opt.id}
                      style={[styles.optCard, horizon === opt.id && styles.optCardActive]}
                      onPress={() => setHorizon(opt.id)}
                    >
                      <Text style={[styles.optTitle, horizon === opt.id && styles.optTitleActive]}>{opt.title}</Text>
                      <Text style={styles.optSub}>{opt.sub}</Text>
                    </PressScale>
                  ))}
                </View>

                <PressScale style={styles.nextBtn} onPress={() => setStep(2)}>
                  <Text style={styles.nextBtnText}>Next question</Text>
                </PressScale>
              </View>
            )}

            {step === 2 && (
              <View style={styles.stepWrap}>
                <Text style={styles.questionNum}>Question 2 of 3</Text>
                <Text style={styles.questionTitle}>How do you react to a sharp –20% market correction?</Text>
                <Text style={styles.questionSub}>Defines whether rebalancing trims winners or adds to momentum.</Text>

                <View style={styles.optionsList}>
                  {[
                    {
                      id: 'PRESERVE',
                      title: 'Capital shield (volatility damping)',
                      sub: 'I prioritize sleep and low drawdowns. Trim volatility quickly.',
                    },
                    {
                      id: 'DISCIPLINED',
                      title: 'Balanced disciplined compounding',
                      sub: 'Hold steady, harvest tax losses, and rebalance systematically.',
                    },
                    {
                      id: 'MOMENTUM',
                      title: 'Aggressive relative momentum',
                      sub: 'Ride asymmetric leaders, boost winners, and compound growth.',
                    },
                  ].map((opt) => (
                    <PressScale
                      key={opt.id}
                      style={[styles.optCard, drawdownReflex === opt.id && styles.optCardActive]}
                      onPress={() => setDrawdownReflex(opt.id as typeof drawdownReflex)}
                    >
                      <Text style={[styles.optTitle, drawdownReflex === opt.id && styles.optTitleActive]}>{opt.title}</Text>
                      <Text style={styles.optSub}>{opt.sub}</Text>
                    </PressScale>
                  ))}
                </View>

                <View style={styles.navRow}>
                  <PressScale style={styles.backBtn} onPress={() => setStep(1)}>
                    <Text style={styles.backBtnText}>Back</Text>
                  </PressScale>
                  <PressScale style={styles.nextBtnFlex} onPress={() => setStep(3)}>
                    <Text style={styles.nextBtnText}>Next question</Text>
                  </PressScale>
                </View>
              </View>
            )}

            {step === 3 && (
              <View style={styles.stepWrap}>
                <Text style={styles.questionNum}>Question 3 of 3</Text>
                <Text style={styles.questionTitle}>What is your core rebalance goal?</Text>
                <Text style={styles.questionSub}>
                  No manual settings tab—our engine sets your mathematical parameters from this answer.
                </Text>

                <View style={styles.optionsList}>
                  {[
                    {
                      id: 'SHIELD',
                      title: 'Conservative (reduce volatility)',
                      sub: 'Focus on downside defense. Never churn for minor gains.',
                    },
                    {
                      id: 'CORE',
                      title: 'Institutional multi-factor core',
                      sub: 'Balanced factor tilt (Quality + Low Vol + Momentum).',
                    },
                    {
                      id: 'EDGE',
                      title: 'Momentum growth (compounding)',
                      sub: 'Let winners run, trim laggards, maximize capital growth.',
                    },
                  ].map((opt) => (
                    <PressScale
                      key={opt.id}
                      style={[styles.optCard, philosophy === opt.id && styles.optCardActive]}
                      onPress={() => setPhilosophy(opt.id as typeof philosophy)}
                    >
                      <Text style={[styles.optTitle, philosophy === opt.id && styles.optTitleActive]}>{opt.title}</Text>
                      <Text style={styles.optSub}>{opt.sub}</Text>
                    </PressScale>
                  ))}
                </View>

                <View style={styles.navRow}>
                  <PressScale style={styles.backBtn} onPress={() => setStep(2)}>
                    <Text style={styles.backBtnText}>Back</Text>
                  </PressScale>
                  <PressScale style={styles.nextBtnFlex} onPress={handleCalculateMandate}>
                    <Text style={styles.nextBtnText}>Analyze & assign</Text>
                  </PressScale>
                </View>
              </View>
            )}

            {step === 4 && assignedResult && (
              <View style={styles.resultWrap}>
                <View style={styles.resultBadge}>
                  <Text style={styles.resultBadgeText}>Mandate optimized via conversational AI</Text>
                </View>

                <Text style={styles.resultMandateName}>{assignedResult.mandate}</Text>
                <Text style={styles.resultType}>{assignedResult.type}</Text>

                <View style={styles.resultRationaleBox}>
                  <Text style={styles.rationaleTitle}>Optimizer configuration applied</Text>
                  <Text style={styles.rationaleDesc}>{assignedResult.rationale}</Text>
                </View>

                <View style={styles.guardrailReminder}>
                  <IconLock size={13} color={COLORS.goldDark} />
                  <Text style={styles.guardrailText}>
                    The “Worth It” gate is active. Rebalances fire only if drift exceeds 2.5% and net projected alpha strictly
                    exceeds STT, DP, and NSE transaction costs.
                  </Text>
                </View>

                <PressScale style={styles.applyBtn} onPress={handleApply}>
                  <Text style={styles.applyBtnText}>Activate mandate in Demat</Text>
                </PressScale>
              </View>
            )}
          </ScrollView>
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
  tagText: {
    ...TYPE.eyebrow,
    color: COLORS.goldDark,
    marginBottom: 2,
  },
  modalTitle: {
    fontFamily: FONTS.serif,
    fontSize: 20,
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
  stepWrap: {
    gap: 10,
    paddingBottom: 12,
  },
  questionNum: {
    ...TYPE.eyebrow,
    color: COLORS.goldDark,
    marginBottom: 0,
  },
  questionTitle: {
    fontFamily: FONTS.serif,
    fontSize: 20,
    color: COLORS.green,
    lineHeight: 26,
  },
  questionSub: {
    ...TYPE.body,
    fontSize: 12.5,
    marginBottom: 4,
  },
  optionsList: {
    gap: 8,
  },
  optCard: {
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.md,
    padding: 14,
  },
  optCardActive: {
    borderColor: COLORS.gold,
    backgroundColor: COLORS.goldTint,
    borderWidth: 1.5,
  },
  optTitle: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
    marginBottom: 2,
  },
  optTitleActive: {
    color: COLORS.goldDark,
  },
  optSub: {
    fontFamily: FONTS.sans,
    fontSize: 11.5,
    color: COLORS.body,
    lineHeight: 16,
  },
  navRow: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 10,
  },
  backBtn: {
    flex: 1,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    paddingVertical: 12,
    borderRadius: RADIUS.pill,
    alignItems: 'center',
  },
  backBtnText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13,
    color: COLORS.body,
  },
  nextBtn: {
    ...PILL_BTN,
    backgroundColor: COLORS.green,
    paddingVertical: 13,
    marginTop: 8,
  },
  nextBtnFlex: {
    ...PILL_BTN,
    flex: 2,
    backgroundColor: COLORS.green,
    paddingVertical: 13,
  },
  nextBtnText: {
    ...TYPE.button,
  },
  resultWrap: {
    alignItems: 'center',
    gap: 12,
    paddingVertical: 8,
    paddingBottom: 16,
  },
  resultBadge: {
    backgroundColor: COLORS.emeraldSoft,
    paddingVertical: 4,
    paddingHorizontal: 12,
    borderRadius: RADIUS.pill,
  },
  resultBadgeText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 9.5,
    color: COLORS.emerald,
    letterSpacing: 0.8,
    textTransform: 'uppercase',
  },
  resultMandateName: {
    fontFamily: FONTS.serif,
    fontSize: 28,
    color: COLORS.green,
  },
  resultType: {
    fontFamily: FONTS.sansMedium,
    fontSize: 13,
    color: COLORS.goldDark,
  },
  resultRationaleBox: {
    ...CARD,
    width: '100%',
  },
  rationaleTitle: {
    ...TYPE.label,
    marginBottom: 6,
  },
  rationaleDesc: {
    ...TYPE.body,
    fontSize: 12.5,
  },
  guardrailReminder: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    borderRadius: RADIUS.md,
    padding: 12,
    width: '100%',
    flexDirection: 'row',
    gap: 8,
    alignItems: 'flex-start',
  },
  guardrailText: {
    flex: 1,
    fontFamily: FONTS.sans,
    fontSize: 11.5,
    color: COLORS.body,
    lineHeight: 16,
  },
  applyBtn: {
    ...PILL_BTN,
    backgroundColor: COLORS.green,
    width: '100%',
    paddingVertical: 14,
    marginTop: 4,
  },
  applyBtnText: {
    ...TYPE.button,
    fontSize: 14,
  },
});
