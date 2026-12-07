import React, { useState } from 'react';
import {
  Alert,
  Platform,
  Pressable,
  StyleSheet,
  Switch,
  Text,
  View,
} from 'react-native';
import {
  IconCheck,
  IconChevronRight,
  IconDownload,
  IconFaceId,
  IconLock,
  IconShield,
  NativeSheet,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS } from '../theme/tokens';
import { BrokerId } from '../types';
import { triggerSelectionHaptic, triggerSuccessHaptic } from '../utils/haptics';

const BROKERS: BrokerId[] = ['Direct Demat', 'Existing Demat (Read-Only)'];

export const AccountCustodySheet: React.FC = () => {
  const {
    accountSheetOpen,
    closeAccountSheet,
    activeBroker,
    setActiveBroker,
    requireFaceId,
    setRequireFaceId,
    hideOnLaunch,
    setHideOnLaunch,
    isPrivacyMode,
    setIsPrivacyMode,
    openOnboarding,
  } = useWealth();

  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  const handleSelectBroker = (broker: BrokerId) => {
    if (broker === activeBroker) return;
    triggerSelectionHaptic();
    setActiveBroker(broker);
    setStatusNotice(`${broker} linked via OAuth. Whole-share routing active.`);
  };

  const handleToggle = (setter: (v: boolean) => void, next: boolean) => {
    triggerSelectionHaptic();
    setter(next);
  };

  const handlePreviewOnboarding = () => {
    triggerSelectionHaptic();
    closeAccountSheet();
    openOnboarding();
  };

  const handleRegulatoryAction = (title: string, message: string) => {
    triggerSelectionHaptic();
    setStatusNotice(message);
    if (Platform.OS !== 'web') {
      Alert.alert(title, message);
    }
  };

  const handleExportAll = () => {
    triggerSuccessHaptic();
    const message = 'Consolidated Demat holdings, FIFO gains, and tax statements prepared.';
    setStatusNotice(message);
    if (Platform.OS !== 'web') {
      Alert.alert('Statements Exported', message);
    }
  };

  return (
    <NativeSheet
      visible={accountSheetOpen}
      onClose={closeAccountSheet}
      title="Account & Custody"
      subtitle="Pranav R. · Your Own Demat"
    >
      {!!statusNotice && (
        <View style={styles.noticeBanner}>
          <IconCheck size={14} color={TOKENS.colors.emerald} />
          <Text style={styles.noticeText}>{statusNotice}</Text>
        </View>
      )}

      {/* Connected Brokers */}
      <Text style={styles.groupLabel}>CONNECTED BROKERS</Text>
      <SurfaceCard padding={16} style={styles.groupCard}>
        <View style={styles.brokerHeader}>
          <View style={styles.brokerTitleWrap}>
            <Text style={styles.rowTitle}>{activeBroker}</Text>
            <Text style={styles.rowSubtitle}>Connected · OAuth Active</Text>
          </View>
          <StatusPill label="Active" tone="emerald" />
        </View>

        <Text style={styles.selectorLabel}>Switch / Link Broker</Text>
        <View style={styles.brokerGrid}>
          {BROKERS.map((broker) => {
            const selected = broker === activeBroker;
            return (
              <Pressable
                key={broker}
                onPress={() => handleSelectBroker(broker)}
                style={({ pressed }) => [
                  styles.brokerPill,
                  selected && styles.brokerPillSelected,
                  pressed && styles.pressedScale,
                ]}
              >
                <Text
                  style={[
                    styles.brokerPillText,
                    selected && styles.brokerPillTextSelected,
                  ]}
                >
                  {broker}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </SurfaceCard>

      {/* Security & Privacy */}
      <Text style={styles.groupLabel}>SECURITY & PRIVACY</Text>
      <SurfaceCard padding={0} style={styles.groupCard}>
        <View style={[styles.settingRow, styles.rowDivider]}>
          <View style={styles.settingIcon}>
            <IconFaceId size={18} color={TOKENS.colors.textPrimary} />
          </View>
          <View style={styles.settingTextWrap}>
            <Text style={styles.rowTitle}>Require Face ID on Rebalance</Text>
            <Text style={styles.rowSubtitle}>Biometric sign-off before broker orders</Text>
          </View>
          <Switch
            value={requireFaceId}
            onValueChange={(v) => handleToggle(setRequireFaceId, v)}
            trackColor={{
              false: 'rgba(25, 40, 17, 0.14)',
              true: TOKENS.colors.emerald,
            }}
            thumbColor="#FFFFFF"
          />
        </View>

        <View style={[styles.settingRow, styles.rowDivider]}>
          <View style={styles.settingIcon}>
            <IconLock size={17} color={TOKENS.colors.textPrimary} />
          </View>
          <View style={styles.settingTextWrap}>
            <Text style={styles.rowTitle}>Hide Balances on Launch</Text>
            <Text style={styles.rowSubtitle}>Start app with portfolio values masked</Text>
          </View>
          <Switch
            value={hideOnLaunch}
            onValueChange={(v) => handleToggle(setHideOnLaunch, v)}
            trackColor={{
              false: 'rgba(25, 40, 17, 0.14)',
              true: TOKENS.colors.emerald,
            }}
            thumbColor="#FFFFFF"
          />
        </View>

        <View style={styles.settingRow}>
          <View style={styles.settingIcon}>
            <IconShield size={17} color={TOKENS.colors.emerald} />
          </View>
          <View style={styles.settingTextWrap}>
            <Text style={styles.rowTitle}>Privacy Mask Active</Text>
            <Text style={styles.rowSubtitle}>Redact all rupee figures on screen</Text>
          </View>
          <Switch
            value={isPrivacyMode}
            onValueChange={(v) => handleToggle(setIsPrivacyMode, v)}
            trackColor={{
              false: 'rgba(25, 40, 17, 0.14)',
              true: TOKENS.colors.emerald,
            }}
            thumbColor="#FFFFFF"
          />
        </View>
      </SurfaceCard>

      {/* Custody & Nominee */}
      <Text style={styles.groupLabel}>CUSTODY & NOMINEE</Text>
      <SurfaceCard padding={0} style={styles.groupCard}>
        <View style={[styles.infoRow, styles.rowDivider]}>
          <Text style={styles.infoLabel}>Demat Account ID</Text>
          <Text style={styles.infoValue}>12081600 •••• 4821</Text>
        </View>

        <View style={[styles.infoRow, styles.rowDivider]}>
          <Text style={styles.infoLabel}>Demat Nominee</Text>
          <Text style={styles.infoValue}>Ananya R. · Spouse · 100%</Text>
        </View>

        <Pressable
          onPress={handlePreviewOnboarding}
          style={({ pressed }) => [
            styles.navRow,
            pressed && styles.rowPressed,
          ]}
        >
          <Text style={styles.rowTitle}>Preview Onboarding Flow</Text>
          <IconChevronRight size={16} color={TOKENS.colors.textTertiary} />
        </Pressable>
      </SurfaceCard>

      {/* Regulatory & Support */}
      <Text style={styles.groupLabel}>REGULATORY & SUPPORT</Text>
      <SurfaceCard padding={0} style={styles.lastCard}>
        <Pressable
          onPress={() =>
            handleRegulatoryAction(
              'Non-Custodial Custody Charter',
              'Securities remain in your personal Demat account. SikkaWealth never pools client funds.'
            )
          }
          style={({ pressed }) => [
            styles.navRow,
            styles.rowDivider,
            pressed && styles.rowPressed,
          ]}
        >
          <View style={styles.navTextWrap}>
            <Text style={styles.rowTitle}>Non-Custodial Custody Charter</Text>
            <Text style={styles.rowSubtitle}>Direct Demat ownership · Zero fund pooling</Text>
          </View>
          <IconChevronRight size={16} color={TOKENS.colors.textTertiary} />
        </Pressable>

        <Pressable
          onPress={() =>
            handleRegulatoryAction(
              'SEBI SCORES 2.0',
              'SEBI Investor Grievance Redressal portal reference ready.'
            )
          }
          style={({ pressed }) => [
            styles.navRow,
            styles.rowDivider,
            pressed && styles.rowPressed,
          ]}
        >
          <View style={styles.navTextWrap}>
            <Text style={styles.rowTitle}>SEBI SCORES 2.0</Text>
            <Text style={styles.rowSubtitle}>Regulatory grievance redressal</Text>
          </View>
          <IconChevronRight size={16} color={TOKENS.colors.textTertiary} />
        </Pressable>

        <Pressable
          onPress={() =>
            handleRegulatoryAction(
              'SMART ODR Portal',
              'Online Dispute Resolution portal reference ready.'
            )
          }
          style={({ pressed }) => [
            styles.navRow,
            styles.rowDivider,
            pressed && styles.rowPressed,
          ]}
        >
          <View style={styles.navTextWrap}>
            <Text style={styles.rowTitle}>SMART ODR Portal</Text>
            <Text style={styles.rowSubtitle}>Securities market arbitration & mediation</Text>
          </View>
          <IconChevronRight size={16} color={TOKENS.colors.textTertiary} />
        </Pressable>

        <Pressable
          onPress={handleExportAll}
          style={({ pressed }) => [
            styles.navRow,
            pressed && styles.rowPressed,
          ]}
        >
          <View style={styles.navTextWrap}>
            <Text style={styles.rowTitle}>Export All Statements</Text>
            <Text style={styles.rowSubtitle}>Demat ledger, FIFO gains &amp; contract notes</Text>
          </View>
          <IconDownload size={16} color={TOKENS.colors.textPrimary} />
        </Pressable>
      </SurfaceCard>
    </NativeSheet>
  );
};

const styles = StyleSheet.create({
  noticeBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: TOKENS.colors.emeraldSoft,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: TOKENS.radius.md,
    marginBottom: 16,
  },
  noticeText: {
    flex: 1,
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  groupLabel: {
    fontSize: 11,
    fontWeight: '600',
    letterSpacing: 0.6,
    color: TOKENS.colors.textTertiary,
    marginBottom: 8,
    marginLeft: 4,
  },
  groupCard: {
    marginBottom: 20,
    overflow: 'hidden',
  },
  lastCard: {
    marginBottom: 8,
    overflow: 'hidden',
  },
  rowDivider: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  brokerHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  brokerTitleWrap: {
    flex: 1,
    paddingRight: 10,
  },
  selectorLabel: {
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    marginBottom: 8,
  },
  brokerGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  brokerPill: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  brokerPillSelected: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  brokerPillText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  brokerPillTextSelected: {
    color: TOKENS.colors.chartreuse,
  },
  pressedScale: {
    transform: [{ scale: 0.98 }],
    opacity: 0.85,
  },
  settingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 13,
  },
  settingIcon: {
    width: 30,
    alignItems: 'flex-start',
    justifyContent: 'center',
  },
  settingTextWrap: {
    flex: 1,
    paddingRight: 10,
  },
  rowTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  rowSubtitle: {
    marginTop: 2,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  infoLabel: {
    fontSize: 14,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  infoValue: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  navRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  navTextWrap: {
    flex: 1,
    paddingRight: 10,
  },
  rowPressed: {
    backgroundColor: TOKENS.colors.groupedFill,
  },
});
