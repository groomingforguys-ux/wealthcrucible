import React from 'react';
import {
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { formatInr } from '../lib/format';
import { fonts, palette, radius } from '../theme/tokens';
import type { BasketScheme } from '../types';
import { CloseIcon, LockIcon } from '../components/Icons';
import { AppButton, Pill } from '../components/Primitives';

interface SleeveDetailSheetProps {
  visible: boolean;
  scheme: BasketScheme | null;
  basketName: string;
  monthlySipInr: number;
  schemesUnlocked: boolean;
  onClose: () => void;
}

function getTaxRules(assetClass: BasketScheme['assetClass']): Array<{
  label: string;
  value: string;
}> {
  if (assetClass === 'Equity') {
    return [
      { label: 'STCG (< 1 year)', value: '20% on gains' },
      { label: 'LTCG (> 1 year)', value: '12.5% above ₹1.25L/yr' },
      { label: 'Exit load', value: 'Typically 0–1% if redeemed within 1 year' },
    ];
  }
  if (assetClass === 'Debt') {
    return [
      { label: 'Capital gains', value: 'Taxed at your income slab rate' },
      { label: 'Holding period', value: 'No LTCG indexation benefit' },
      { label: 'Exit load', value: 'Scheme-specific (often nil on short-duration)' },
    ];
  }
  return [
    { label: 'Equity-oriented (≥65%)', value: 'STCG 20% (<1 yr) · LTCG 12.5% (>1 yr)' },
    { label: 'Non-equity (<65%)', value: 'Taxed per holding & income slab rules' },
    { label: 'Exit load', value: 'Depends on AMC offer document' },
  ];
}

export const SleeveDetailSheet: React.FC<SleeveDetailSheetProps> = ({
  visible,
  scheme,
  basketName,
  monthlySipInr,
  schemesUnlocked,
  onClose,
}) => {
  if (!scheme) return null;

  const monthlySplit = Math.round((monthlySipInr * scheme.weightPct) / 100);
  const taxRows = getTaxRules(scheme.assetClass);

  return (
    <Modal
      visible={visible}
      animationType="slide"
      transparent
      onRequestClose={onClose}
    >
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <View style={{ flex: 1, gap: 6 }}>
              <Pill label={`${scheme.weightPct}% weight`} tone="acid" />
              <Text style={styles.title}>
                {schemesUnlocked ? scheme.name : scheme.category}
              </Text>
            </View>
            <Pressable onPress={onClose} hitSlop={10} style={styles.closeBtn}>
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView
            showsVerticalScrollIndicator={false}
            contentContainerStyle={styles.content}
          >
            <View style={styles.metricRow}>
              <View style={styles.metricCard}>
                <Text style={styles.metricLabel}>Your Monthly Split</Text>
                <Text style={styles.metricVal}>
                  {formatInr(monthlySplit)}
                </Text>
              </View>
              <View style={styles.metricCard}>
                <Text style={styles.metricLabel}>Asset Class</Text>
                <Text style={styles.metricVal}>{scheme.assetClass}</Text>
              </View>
            </View>

            <View style={styles.infoCard}>
              <Text style={styles.infoTitle}>
                Role in {basketName} Basket
              </Text>
              <Text style={styles.infoBody}>
                {scheme.role}. Held as a Regular Growth sleeve under your
                personal PAN folio with automatic drift monitoring on every new
                SIP instalment.
              </Text>
            </View>

            <View style={styles.infoCard}>
              <Text style={styles.infoTitle}>
                Tax &amp; Exit Load (Factual Indian MF Rules)
              </Text>
              {taxRows.map((row, idx) => (
                <View
                  key={row.label}
                  style={[styles.taxRow, idx > 0 && styles.taxDivider]}
                >
                  <Text style={styles.taxLabel}>{row.label}</Text>
                  <Text style={styles.taxVal}>{row.value}</Text>
                </View>
              ))}
            </View>

            {!schemesUnlocked ? (
              <View style={styles.lockBox}>
                <LockIcon size={14} color={palette.inkMuted} />
                <Text style={styles.lockText}>
                  Exact AMC Regular Growth scheme name unlocks after KYC
                  verification under AMFI distribution guidelines.
                </Text>
              </View>
            ) : null}

            <AppButton
              label="Done"
              variant="primary"
              onPress={onClose}
              style={{ marginTop: 4 }}
            />
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(24, 36, 24, 0.45)',
    justifyContent: 'flex-end',
  },
  sheet: {
    backgroundColor: palette.bg,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    paddingTop: 10,
    paddingBottom: Platform.OS === 'ios' ? 30 : 20,
    maxHeight: '88%',
  },
  handle: {
    alignSelf: 'center',
    width: 40,
    height: 4,
    borderRadius: 99,
    backgroundColor: palette.borderStrong,
    marginBottom: 12,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingBottom: 12,
    gap: 12,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 21,
    letterSpacing: -0.5,
    color: palette.ink,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  content: {
    paddingHorizontal: 20,
    gap: 12,
  },
  metricRow: {
    flexDirection: 'row',
    gap: 10,
  },
  metricCard: {
    flex: 1,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
    gap: 4,
  },
  metricLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  metricVal: {
    fontFamily: fonts.displayBold,
    fontSize: 19,
    letterSpacing: -0.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  infoCard: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
    gap: 8,
  },
  infoTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  infoBody: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    lineHeight: 18.5,
    color: palette.inkSecondary,
  },
  taxRow: {
    gap: 2,
    paddingTop: 6,
  },
  taxDivider: {
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  taxLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  taxVal: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  lockBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: palette.surfaceMuted,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: palette.border,
    padding: 12,
  },
  lockText: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16.5,
    color: palette.inkSecondary,
  },
});
