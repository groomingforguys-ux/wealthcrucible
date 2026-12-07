import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import {
  IconCheck,
  IconClose,
  MoneyText,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TOKENS } from '../theme/tokens';
import { triggerSelectionHaptic, triggerSuccessHaptic } from '../utils/haptics';

const SIP_TYPES: ('Regular' | 'Step-Up' | 'Flexible')[] = ['Regular', 'Step-Up', 'Flexible'];

export const FundsSipSheet: React.FC = () => {
  const {
    fundsSipOpen,
    closeFundsSip,
    sipPlans,
    toggleSipStatus,
    fixFailedSip,
    addSipPlan,
  } = useWealth();

  const [newSipType, setNewSipType] = useState<'Regular' | 'Step-Up' | 'Flexible'>('Regular');
  const [withdrawRequested, setWithdrawRequested] = useState(false);

  return (
    <Modal
      visible={fundsSipOpen}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={closeFundsSip}
    >
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>FUNDS, SIP &amp; AUTOPAY</Text>
            <Text style={styles.title}>SIP Manager &amp; Status</Text>
          </View>
          <Pressable onPress={closeFundsSip} style={styles.closeBtn}>
            <IconClose size={18} color={TOKENS.colors.textPrimary} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          {/* Honest Settlement Notice */}
          <SurfaceCard padding={14} style={styles.noticeCard}>
            <Text style={styles.noticeTitle}>Payment Gateway &amp; Bank Settlement</Text>
            <Text style={styles.noticeBody}>
              Live UPI/Razorpay/Cashfree bank debits are skipped while company bank settlement onboarding is in progress. SIP schedules &amp; retry flows below are interactive previews.
            </Text>
          </SurfaceCard>

          {/* Active & Failed SIPs */}
          <Text style={styles.sectionHeading}>YOUR SIPS</Text>
          {sipPlans.map((sip) => (
            <SurfaceCard key={sip.id} padding={16} style={styles.sipCard}>
              <View style={styles.sipTopRow}>
                <View>
                  <Text style={styles.sipTitle}>Sikka {sip.basketId} · {sip.sipType} SIP</Text>
                  <Text style={styles.sipSub}>Next: {sip.nextDate}</Text>
                </View>
                <StatusPill
                  label={sip.status}
                  tone={sip.status === 'Active' ? 'emerald' : sip.status === 'Failed' ? 'amber' : 'neutral'}
                />
              </View>

              <MoneyText amount={sip.amountINR} style={styles.sipAmount} />

              {sip.failedReason && (
                <View style={styles.failedBox}>
                  <Text style={styles.failedText}>{sip.failedReason}</Text>
                  <Pressable
                    onPress={() => {
                      triggerSuccessHaptic();
                      fixFailedSip(sip.id);
                    }}
                    style={styles.fixBtn}
                  >
                    <Text style={styles.fixBtnText}>1-Tap Fix &amp; Retry</Text>
                  </Pressable>
                </View>
              )}

              {sip.status !== 'Failed' && (
                <Pressable
                  onPress={() => {
                    triggerSelectionHaptic();
                    toggleSipStatus(sip.id);
                  }}
                  style={styles.pauseBtn}
                >
                  <Text style={styles.pauseBtnText}>
                    {sip.status === 'Active' ? 'Pause / Skip Next Debit' : 'Resume SIP'}
                  </Text>
                </Pressable>
              )}
            </SurfaceCard>
          ))}

          {/* Groww-style Plain SIP Types */}
          <SurfaceCard padding={16} style={styles.sipCard}>
            <Text style={styles.sipTitle}>Start a SIP by Type</Text>
            <View style={styles.typeRow}>
              {SIP_TYPES.map((t) => (
                <Pressable
                  key={t}
                  onPress={() => {
                    triggerSelectionHaptic();
                    setNewSipType(t);
                  }}
                  style={[styles.typeChip, newSipType === t && styles.typeChipActive]}
                >
                  <Text style={[styles.typeChipText, newSipType === t && styles.typeChipTextActive]}>
                    {t}
                  </Text>
                </Pressable>
              ))}
            </View>
            <Pressable
              onPress={() => {
                triggerSuccessHaptic();
                addSipPlan('CORE', newSipType, 10000);
              }}
              style={styles.primaryBtn}
            >
              <Text style={styles.primaryBtnText}>Add ₹10,000 {newSipType} SIP (Preview)</Text>
            </Pressable>
          </SurfaceCard>

          {/* Payment-to-Demat Status Tracker */}
          <SurfaceCard padding={16} style={styles.sipCard}>
            <Text style={styles.sipTitle}>End-to-End Settlement Tracker</Text>
            <View style={styles.trackerList}>
              {[
                { label: '1. Mandate / Payment Initiated', done: true },
                { label: '2. Basket Order Staged (Whole Shares)', done: true },
                { label: '3. NSE / BSE Exchange Execution (2FA)', done: true },
                { label: '4. CDSL / NSDL Demat Delivery (T+1)', done: false },
              ].map((step) => (
                <View key={step.label} style={styles.trackerRow}>
                  <IconCheck
                    size={15}
                    color={step.done ? TOKENS.colors.emerald : TOKENS.colors.textTertiary}
                  />
                  <Text style={[styles.trackerText, step.done && styles.trackerTextDone]}>
                    {step.label}
                  </Text>
                </View>
              ))}
            </View>
          </SurfaceCard>

          {/* Withdraw Estimate */}
          <SurfaceCard padding={16} style={styles.sipCard}>
            <Text style={styles.sipTitle}>Withdraw &amp; Exit-Load Estimate</Text>
            <Text style={styles.sipSub}>
              SikkaWealth baskets carry ₹0 exit load. Estimated LTCG/STCG tax &amp; STT are shown before sale; T+1 settlement credits your linked bank.
            </Text>
            <Pressable
              onPress={() => {
                triggerSelectionHaptic();
                setWithdrawRequested((v) => !v);
              }}
              style={styles.pauseBtn}
            >
              <Text style={styles.pauseBtnText}>
                {withdrawRequested ? '✓ Withdrawal Estimate Previewed' : 'Preview Withdrawal Estimate'}
              </Text>
            </Pressable>
          </SurfaceCard>
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: TOKENS.colors.canvas },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingTop: 14,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  eyebrow: { fontSize: 10, fontWeight: '700', letterSpacing: 1.0, color: TOKENS.colors.textSecondary },
  title: { fontSize: 22, fontWeight: '700', color: TOKENS.colors.textPrimary, marginTop: 2 },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: { padding: 20, paddingBottom: 40, gap: 14 },
  noticeCard: { backgroundColor: TOKENS.colors.amberSoft, borderColor: TOKENS.colors.amberBorder, gap: 4 },
  noticeTitle: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.amber },
  noticeBody: { fontSize: 12, lineHeight: 17, color: TOKENS.colors.textPrimary },
  sectionHeading: { fontSize: 11, fontWeight: '700', letterSpacing: 0.9, color: TOKENS.colors.textSecondary },
  sipCard: { gap: 10 },
  sipTopRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  sipTitle: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  sipSub: { fontSize: 12, lineHeight: 17, color: TOKENS.colors.textSecondary, marginTop: 2 },
  sipAmount: { fontSize: 20, fontWeight: '700', color: TOKENS.colors.textPrimary },
  failedBox: { padding: 12, borderRadius: 10, backgroundColor: TOKENS.colors.amberSoft, gap: 8 },
  failedText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.amber },
  fixBtn: {
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: 8,
    backgroundColor: TOKENS.colors.darkCard,
  },
  fixBtnText: { fontSize: 12, fontWeight: '700', color: TOKENS.colors.chartreuse },
  pauseBtn: {
    minHeight: 40,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 12,
  },
  pauseBtnText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.textPrimary },
  typeRow: { flexDirection: 'row', gap: 8 },
  typeChip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 999, backgroundColor: TOKENS.colors.groupedFill },
  typeChipActive: { backgroundColor: TOKENS.colors.darkCard },
  typeChipText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.textSecondary },
  typeChipTextActive: { color: TOKENS.colors.chartreuse },
  primaryBtn: {
    minHeight: 44,
    borderRadius: 12,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryBtnText: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textInverse },
  trackerList: { gap: 8 },
  trackerRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  trackerText: { fontSize: 12, color: TOKENS.colors.textSecondary },
  trackerTextDone: { color: TOKENS.colors.textPrimary, fontWeight: '600' },
});
