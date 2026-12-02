import React, { useMemo, useState } from 'react';
import {
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import {
  IconShield,
  NativeSheet,
  SegmentedControl,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { formatINR } from '../utils/format';
import { triggerSelectionHaptic, triggerSuccessHaptic } from '../utils/haptics';

type DeployMode = 'One-Time' | 'Monthly SIP';

const MODE_OPTIONS: { label: string; value: DeployMode }[] = [
  { label: 'One-Time', value: 'One-Time' },
  { label: 'Monthly SIP', value: 'Monthly SIP' },
];

const PRESETS = [25000, 50000, 100000, 500000];

export const InvestSheet: React.FC = () => {
  const {
    investSheetOpen,
    closeInvestSheet,
    driftPct,
    activeStrategy,
    deployCash,
  } = useWealth();

  const [rawAmount, setRawAmount] = useState('50000');
  const [mode, setMode] = useState<DeployMode>('One-Time');

  const amount = useMemo(() => {
    const cleaned = rawAmount.replace(/[^0-9]/g, '');
    return cleaned ? parseInt(cleaned, 10) : 0;
  }, [rawAmount]);

  const projectedDrift = Math.max(0.6, driftPct - 2.4).toFixed(1);

  const routingPreview = useMemo(() => {
    const safeAmount = Math.max(0, amount);
    const equityAmt = Math.round(safeAmount * 0.56);
    const goldAmt = Math.round(safeAmount * 0.24);
    const debtAmt = Math.max(0, safeAmount - equityAmt - goldAmt);
    return [
      { label: 'Quality Equity (ICICIBANK, HDFCBANK)', amount: equityAmt },
      { label: 'Sovereign Gold (SGBFEB32IV)', amount: goldAmt },
      { label: 'Short Debt (GILT5YBEES)', amount: debtAmt },
    ];
  }, [amount]);

  const handleDeploy = () => {
    if (amount <= 0) return;
    triggerSuccessHaptic();
    deployCash(amount, mode);
    closeInvestSheet();
  };

  return (
    <NativeSheet
      visible={investSheetOpen}
      onClose={closeInvestSheet}
      title="Deploy Capital"
      subtitle="Smart underweight routing · Direct Demat"
      footer={
        <Pressable
          onPress={handleDeploy}
          disabled={amount <= 0}
          style={({ pressed }) => [
            styles.deployBtn,
            amount <= 0 && styles.deployBtnDisabled,
            pressed && amount > 0 && styles.pressedScale,
          ]}
        >
          <Text style={styles.deployBtnText}>Deploy to Demat</Text>
        </Pressable>
      }
    >
      <View style={styles.body}>
        {/* Mode Selector */}
        <SegmentedControl
          options={MODE_OPTIONS}
          value={mode}
          onChange={setMode}
        />

        {/* Amount Input */}
        <SurfaceCard padding={16} style={styles.inputCard}>
          <View style={styles.inputTopRow}>
            <Text style={styles.inputLabel}>
              {mode === 'Monthly SIP' ? 'Monthly SIP Amount' : 'Capital to Deploy'}
            </Text>
            <StatusPill label={activeStrategy} tone="neutral" />
          </View>

          <View style={styles.inputRow}>
            <Text style={styles.rupeePrefix}>₹</Text>
            <TextInput
              value={rawAmount}
              onChangeText={(txt) => setRawAmount(txt.replace(/[^0-9]/g, ''))}
              keyboardType="number-pad"
              placeholder="50000"
              placeholderTextColor={TOKENS.colors.textTertiary}
              style={styles.amountInput}
              maxLength={9}
            />
          </View>

          {amount > 0 && (
            <Text style={styles.formattedHelper}>{formatINR(amount)}</Text>
          )}
        </SurfaceCard>

        {/* Quick Presets */}
        <View style={styles.presetsRow}>
          {PRESETS.map((preset) => {
            const active = amount === preset;
            return (
              <Pressable
                key={preset}
                onPress={() => {
                  triggerSelectionHaptic();
                  setRawAmount(String(preset));
                }}
                style={({ pressed }) => [
                  styles.presetPill,
                  active && styles.presetPillActive,
                  pressed && styles.pressedScale,
                ]}
              >
                <Text
                  style={[
                    styles.presetText,
                    active && styles.presetTextActive,
                  ]}
                  numberOfLines={1}
                >
                  {formatINR(preset)}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {/* Smart Underweight Routing Preview */}
        <SurfaceCard variant="grouped" padding={16} style={styles.previewCard}>
          <View style={styles.previewHeader}>
            <IconShield size={17} color={TOKENS.colors.emerald} />
            <Text style={TYPOGRAPHY.cardTitle}>Smart Underweight Routing</Text>
          </View>

          <Text style={styles.previewSummary}>
            Reduces portfolio drift {driftPct.toFixed(1)}% → {projectedDrift}% with zero sells and ₹0 capital gains tax
          </Text>

          <View style={styles.sleeveList}>
            {routingPreview.map((row, idx) => (
              <View
                key={row.label}
                style={[
                  styles.sleeveRow,
                  idx < routingPreview.length - 1 && styles.sleeveRowBorder,
                ]}
              >
                <Text style={styles.sleeveLabel} numberOfLines={1}>
                  {row.label}
                </Text>
                <Text style={styles.sleeveAmount}>{formatINR(row.amount)}</Text>
              </View>
            ))}
          </View>
        </SurfaceCard>
      </View>
    </NativeSheet>
  );
};

const styles = StyleSheet.create({
  body: {
    gap: 16,
  },
  inputCard: {
    gap: 8,
  },
  inputTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  inputLabel: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  inputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  rupeePrefix: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 30,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  amountInput: {
    flex: 1,
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 30,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    paddingVertical: 4,
    ...TABULAR_NUMS,
  },
  formattedHelper: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  presetsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  presetPill: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.pillFill,
  },
  presetPillActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  presetText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.darkCard,
    ...TABULAR_NUMS,
  },
  presetTextActive: {
    color: TOKENS.colors.textInverse,
  },
  previewCard: {
    borderRadius: TOKENS.radius.lg,
    gap: 10,
  },
  previewHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  previewSummary: {
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  sleeveList: {
    marginTop: 2,
  },
  sleeveRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 9,
    gap: 10,
  },
  sleeveRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  sleeveLabel: {
    flex: 1,
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textPrimary,
  },
  sleeveAmount: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  deployBtn: {
    height: 50,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  deployBtnDisabled: {
    opacity: 0.45,
  },
  deployBtnText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 15,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  pressedScale: {
    transform: [{ scale: 0.98 }],
    opacity: 0.9,
  },
});
