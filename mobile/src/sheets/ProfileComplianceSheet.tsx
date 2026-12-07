import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  View,
} from 'react-native';
import {
  IconClose,
  IconShield,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TOKENS } from '../theme/tokens';
import { triggerSelectionHaptic, triggerSuccessHaptic } from '../utils/haptics';

const ADVISER_SLOTS = ['Tomorrow 12:30 PM', 'Tomorrow 3:30 PM', 'Thu 11:00 AM'];

export const ProfileComplianceSheet: React.FC = () => {
  const {
    profileOpen,
    closeProfile,
    kycState,
    riskProfile,
    activeBroker,
    openOnboarding,
    openRiskProfile,
    openAccountSheet,
    openInvestorEducation,
    requireFaceId,
    setRequireFaceId,
    notificationPrefs,
    updateNotificationPrefs,
  } = useWealth();

  const [bookedSlot, setBookedSlot] = useState<string | null>(null);

  return (
    <Modal
      visible={profileOpen}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={closeProfile}
    >
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>PROFILE, NOTIFICATIONS &amp; COMPLIANCE</Text>
            <Text style={styles.title}>Priyankit · Account Hub</Text>
          </View>
          <Pressable onPress={closeProfile} style={styles.closeBtn}>
            <IconClose size={18} color={TOKENS.colors.textPrimary} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          {/* Invsify-style Adviser Booking + Fee-Only Line */}
          <SurfaceCard padding={16} style={styles.adviserCard}>
            <View style={styles.rowBetween}>
              <Text style={styles.adviserTitle}>Talk to an Advisor</Text>
              <StatusPill label="Fee-Only · Zero Commissions" tone="emerald" />
            </View>
            <Text style={styles.adviserSub}>
              Paid transparently—never by product commissions. Next free slots:
            </Text>
            <View style={styles.slotsRow}>
              {ADVISER_SLOTS.map((slot) => {
                const active = bookedSlot === slot;
                return (
                  <Pressable
                    key={slot}
                    onPress={() => {
                      triggerSuccessHaptic();
                      setBookedSlot(slot);
                    }}
                    style={[styles.slotChip, active && styles.slotChipActive]}
                  >
                    <Text style={[styles.slotText, active && styles.slotTextActive]}>
                      {active ? `✓ ${slot}` : slot}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          </SurfaceCard>

          {/* Profile & Custody Items */}
          <Text style={styles.sectionHeading}>PROFILE &amp; DOCUMENTS</Text>
          <SurfaceCard padding={16} style={styles.card}>
            <Pressable
              onPress={() => {
                closeProfile();
                openOnboarding();
              }}
              style={styles.itemRow}
            >
              <View>
                <Text style={styles.itemTitle}>KYC &amp; Nominee Status</Text>
                <Text style={styles.itemSub}>
                  PAN {kycState.panCompleted ? 'Done' : 'Pending'} · e-KYC {kycState.ekycCompleted ? 'Done' : 'Pending'} · Demat ({kycState.dematRoute === 'sikka_direct' ? 'Direct' : 'Read-Only'})
                </Text>
              </View>
              <Text style={styles.linkText}>Edit</Text>
            </Pressable>

            <Pressable
              onPress={() => {
                closeProfile();
                openAccountSheet();
              }}
              style={styles.itemRow}
            >
              <View>
                <Text style={styles.itemTitle}>Linked Demat &amp; Bank</Text>
                <Text style={styles.itemSub}>{activeBroker} · Direct CDSL Custody</Text>
              </View>
              <Text style={styles.linkText}>Manage</Text>
            </Pressable>

            <Pressable
              onPress={() => {
                closeProfile();
                openRiskProfile();
              }}
              style={styles.itemRow}
            >
              <View>
                <Text style={styles.itemTitle}>Risk Profile</Text>
                <Text style={styles.itemSub}>
                  {riskProfile.tier} · Recommended: Sikka {riskProfile.recommendedBasket}
                </Text>
              </View>
              <Text style={styles.linkText}>Retake</Text>
            </Pressable>
          </SurfaceCard>

          {/* Notification Center */}
          <Text style={styles.sectionHeading}>NOTIFICATIONS</Text>
          <SurfaceCard padding={16} style={styles.card}>
            {[
              { key: 'tradeDone', label: 'Trade Executed & Settled' },
              { key: 'sipAlert', label: 'SIP Debited or Failed' },
              { key: 'rebalanceReady', label: 'Rebalance Drift Ready' },
              { key: 'taxDeadline', label: 'Sec 112A Tax Deadline' },
              { key: 'quietHours', label: 'Quiet Hours (10 PM – 8 AM)' },
            ].map((item) => {
              const val = notificationPrefs[item.key as keyof typeof notificationPrefs];
              return (
                <View key={item.key} style={styles.switchRow}>
                  <Text style={styles.itemTitle}>{item.label}</Text>
                  <Switch
                    value={val}
                    onValueChange={(next) => {
                      triggerSelectionHaptic();
                      updateNotificationPrefs({ [item.key]: next });
                    }}
                    trackColor={{ false: TOKENS.colors.groupedFill, true: TOKENS.colors.emerald }}
                  />
                </View>
              );
            })}
          </SurfaceCard>

          {/* Security & Bilingual Learn */}
          <SurfaceCard padding={16} style={styles.card}>
            <View style={styles.switchRow}>
              <Text style={styles.itemTitle}>Biometric / App Lock</Text>
              <Switch
                value={requireFaceId}
                onValueChange={(v) => {
                  triggerSelectionHaptic();
                  setRequireFaceId(v);
                }}
                trackColor={{ false: TOKENS.colors.groupedFill, true: TOKENS.colors.emerald }}
              />
            </View>
            <Pressable
              onPress={() => {
                closeProfile();
                openInvestorEducation();
              }}
              style={styles.itemRow}
            >
              <View>
                <Text style={styles.itemTitle}>Investor Education &amp; Jargon (EN / HI)</Text>
                <Text style={styles.itemSub}>Plain-language SEBI awareness &amp; glossary</Text>
              </View>
              <Text style={styles.linkText}>Open</Text>
            </Pressable>
          </SurfaceCard>

          {/* Compliance Footer (No fake registration number — RIA tag only) */}
          <SurfaceCard padding={16} style={styles.complianceCard}>
            <View style={styles.rowStart}>
              <IconShield size={16} color={TOKENS.colors.emerald} />
              <Text style={styles.complianceTitle}>RIA · Compliance &amp; Grievance</Text>
            </View>
            <Text style={styles.complianceBody}>
              Advisory fees are transparent and zero-commission. Securities investments are subject to market risks. Grievance redressal: SCORES (scores.sebi.gov.in) · Support: support@sikkawealth.com.
            </Text>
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
  title: { fontSize: 21, fontWeight: '700', color: TOKENS.colors.textPrimary, marginTop: 2 },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: { padding: 20, paddingBottom: 40, gap: 14 },
  adviserCard: { backgroundColor: TOKENS.colors.darkCard, gap: 8 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  adviserTitle: { fontSize: 16, fontWeight: '700', color: TOKENS.colors.textInverse },
  adviserSub: { fontSize: 12, lineHeight: 17, color: TOKENS.colors.textInverseMuted },
  slotsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 4 },
  slotChip: {
    paddingHorizontal: 10,
    paddingVertical: 7,
    borderRadius: 8,
    backgroundColor: 'rgba(255,255,255,0.12)',
  },
  slotChipActive: { backgroundColor: TOKENS.colors.chartreuse },
  slotText: { fontSize: 11, fontWeight: '700', color: TOKENS.colors.textInverse },
  slotTextActive: { color: TOKENS.colors.darkCard },
  sectionHeading: { fontSize: 11, fontWeight: '700', letterSpacing: 0.9, color: TOKENS.colors.textSecondary },
  card: { gap: 12 },
  itemRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 10 },
  itemTitle: { fontSize: 14, fontWeight: '600', color: TOKENS.colors.textPrimary },
  itemSub: { fontSize: 12, color: TOKENS.colors.textSecondary, marginTop: 2 },
  linkText: { fontSize: 12, fontWeight: '700', color: TOKENS.colors.emerald },
  switchRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  complianceCard: { backgroundColor: TOKENS.colors.groupedFill, gap: 6 },
  rowStart: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  complianceTitle: { fontSize: 12, fontWeight: '700', color: TOKENS.colors.textPrimary },
  complianceBody: { fontSize: 11, lineHeight: 16, color: TOKENS.colors.textSecondary },
});
