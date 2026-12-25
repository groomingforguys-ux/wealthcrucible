import React, { useEffect, useMemo, useState } from 'react';
import {
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { formatInr } from '../lib/format';
import { computeDriftAwareSipSplit, type AssetSplit } from '../lib/sipRouter';
import { fonts, palette, radius } from '../theme/tokens';
import type { MfdBasketSpec } from '../types';
import { CloseIcon } from '../components/Icons';
import { AppButton, Pill } from '../components/Primitives';
import { SlidingSegmentedControl } from '../components/Motion';
import { WealthCurveChart } from '../components/WealthCurveChart';

interface PlanSimulatorSheetProps {
  visible: boolean;
  basket: MfdBasketSpec;
  initialSipInr: number;
  initialLumpsumInr: number;
  onClose: () => void;
  onStartPlan: (params: { sipInr: number; lumpsumInr: number }) => void;
}

type ScenarioKey = 'target' | 'rally' | 'dip';

const SIP_PRESETS = [10000, 25000, 50000, 100000];
const HORIZON_PRESETS = [3, 5, 10, 15];

function getTargetSplit(basket: MfdBasketSpec): AssetSplit {
  const split: AssetSplit = { Equity: 0, Debt: 0, Hybrid: 0 };
  for (const a of basket.allocation) {
    if (a.assetClass === 'Equity') split.Equity += a.pct;
    else if (a.assetClass === 'Debt') split.Debt += a.pct;
    else split.Hybrid += a.pct;
  }
  return split;
}

function buildScenarioActualSplit(
  target: AssetSplit,
  deltaEq: number
): AssetSplit {
  const newEq = Math.max(0, Math.min(100, target.Equity + deltaEq));
  const actualDelta = newEq - target.Equity;
  const remaining = Math.max(0, 100 - newEq);
  const nonEqTarget = target.Debt + target.Hybrid;
  if (nonEqTarget <= 0) {
    return { Equity: newEq, Debt: remaining, Hybrid: 0 };
  }
  const debtRatio = target.Debt / nonEqTarget;
  const debt = Math.round(remaining * debtRatio);
  const hybrid = Math.max(0, remaining - debt);
  if (actualDelta === 0) return target;
  return { Equity: newEq, Debt: debt, Hybrid: hybrid };
}

export const PlanSimulatorSheet: React.FC<PlanSimulatorSheetProps> = ({
  visible,
  basket,
  initialSipInr,
  initialLumpsumInr,
  onClose,
  onStartPlan,
}) => {
  const [sipText, setSipText] = useState(String(initialSipInr || 25000));
  const [horizonYears, setHorizonYears] = useState(10);
  const [scenario, setScenario] = useState<ScenarioKey>('rally');

  useEffect(() => {
    if (visible) {
      setSipText(String(initialSipInr > 0 ? initialSipInr : 25000));
    }
  }, [visible, initialSipInr]);

  const sipInr = Math.max(0, Number(sipText.replace(/[^0-9]/g, '')) || 0);
  const assumedRatePct =
    basket.id === 'conservative' ? 8 : basket.id === 'moderate' ? 10.5 : 12;

  const targetSplit = useMemo(() => getTargetSplit(basket), [basket]);
  const actualSplit = useMemo(() => {
    const delta = scenario === 'rally' ? 15 : scenario === 'dip' ? -15 : 0;
    return buildScenarioActualSplit(targetSplit, delta);
  }, [targetSplit, scenario]);

  const routing = useMemo(
    () =>
      computeDriftAwareSipSplit({
        monthlySipInr: Math.max(1000, sipInr),
        targetSplit,
        actualSplit,
      }),
    [sipInr, targetSplit, actualSplit]
  );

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
              <Pill label={`${basket.name} Basket`} tone="acid" />
              <Text style={styles.title}>Plan &amp; Drift Simulator</Text>
            </View>
            <Pressable onPress={onClose} hitSlop={10} style={styles.closeBtn}>
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView
            showsVerticalScrollIndicator={false}
            contentContainerStyle={styles.scrollContent}
          >
            {/* Section 1: Interactive Inputs & Wealth Curve */}
            <Text style={styles.sectionLabel}>Monthly SIP</Text>
            <View style={styles.chipRow}>
              {SIP_PRESETS.map((amt) => {
                const active = sipInr === amt;
                return (
                  <Pressable
                    key={amt}
                    onPress={() => {
                      Haptics.selectionAsync().catch(() => {});
                      setSipText(String(amt));
                    }}
                    style={[styles.pillBtn, active && styles.pillBtnActive]}
                  >
                    <Text
                      style={[
                        styles.pillBtnText,
                        active && styles.pillBtnTextActive,
                      ]}
                    >
                      {formatInr(amt, true)}
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            <TextInput
              value={sipText}
              onChangeText={(txt) => setSipText(txt.replace(/[^0-9]/g, ''))}
              keyboardType="numeric"
              placeholder="25000"
              placeholderTextColor={palette.inkMuted}
              style={styles.input}
            />

            <Text style={styles.sectionLabel}>Horizon</Text>
            <View style={styles.chipRow}>
              {HORIZON_PRESETS.map((y) => {
                const active = horizonYears === y;
                return (
                  <Pressable
                    key={y}
                    onPress={() => {
                      Haptics.selectionAsync().catch(() => {});
                      setHorizonYears(y);
                    }}
                    style={[styles.pillBtn, active && styles.pillBtnActive]}
                  >
                    <Text
                      style={[
                        styles.pillBtnText,
                        active && styles.pillBtnTextActive,
                      ]}
                    >
                      {y}Y
                    </Text>
                  </Pressable>
                );
              })}
            </View>

            <WealthCurveChart
              monthlySipInr={sipInr}
              lumpsumInr={initialLumpsumInr}
              annualRatePct={assumedRatePct}
              years={horizonYears}
            />
            <Text style={styles.quietNote}>
              Illustrative math only · Mutual fund returns are market-linked and
              not guaranteed.
            </Text>

            {/* Section 2: Live Drift-Aware SIP Stress Test */}
            <View style={styles.sectionBlock}>
              <Text style={styles.sectionTitle}>
                Live Drift-Aware SIP Stress Test
              </Text>
              <SlidingSegmentedControl<ScenarioKey>
                options={[
                  { value: 'target', label: 'On Target' },
                  { value: 'rally', label: 'Eq +15%' },
                  { value: 'dip', label: 'Eq −15%' },
                ]}
                value={scenario}
                onChange={setScenario}
              />

              <View style={styles.compareCard}>
                <View style={styles.compareCol}>
                  <Text style={styles.compareHead}>Standard SIP</Text>
                  <Text style={styles.compareRow}>
                    Equity {formatInr(routing.standardInr.Equity)}
                  </Text>
                  <Text style={styles.compareRow}>
                    Debt {formatInr(routing.standardInr.Debt)}
                  </Text>
                  {routing.standardInr.Hybrid > 0 ? (
                    <Text style={styles.compareRow}>
                      Hybrid {formatInr(routing.standardInr.Hybrid)}
                    </Text>
                  ) : null}
                </View>
                <View style={styles.compareDivider} />
                <View style={styles.compareCol}>
                  <Text style={[styles.compareHead, { color: palette.success }]}>
                    Sikka Drift-Aware
                  </Text>
                  <Text style={[styles.compareRow, styles.compareStrong]}>
                    Equity {formatInr(routing.routedInr.Equity)}
                  </Text>
                  <Text style={[styles.compareRow, styles.compareStrong]}>
                    Debt {formatInr(routing.routedInr.Debt)}
                  </Text>
                  {routing.routedInr.Hybrid > 0 ? (
                    <Text style={[styles.compareRow, styles.compareStrong]}>
                      Hybrid {formatInr(routing.routedInr.Hybrid)}
                    </Text>
                  ) : null}
                </View>
              </View>

              <Text style={styles.reasonText}>{routing.reason}</Text>
              <Text style={styles.taxFreeTag}>
                ₹0 sold · ₹0 tax triggered
              </Text>
            </View>

            {/* Section 3: Live Sleeve Rupee Breakdown */}
            <View style={styles.sectionBlock}>
              <Text style={styles.sectionTitle}>Monthly Sleeve Breakdown</Text>
              <View style={styles.sleeveBox}>
                {basket.schemes.map((s, idx) => {
                  const rupees = Math.round((sipInr * s.weightPct) / 100);
                  return (
                    <View
                      key={s.name}
                      style={[
                        styles.sleeveRow,
                        idx > 0 && styles.sleeveDivider,
                      ]}
                    >
                      <Text style={styles.sleeveCat} numberOfLines={1}>
                        {s.category}
                      </Text>
                      <Text style={styles.sleeveNums}>
                        {s.weightPct}% · {formatInr(rupees)}
                      </Text>
                    </View>
                  );
                })}
              </View>
            </View>
          </ScrollView>

          <View style={styles.footer}>
            <AppButton
              label={`Start Investing ${formatInr(sipInr)}/mo`}
              variant="acid"
              onPress={() =>
                onStartPlan({ sipInr, lumpsumInr: initialLumpsumInr })
              }
            />
          </View>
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
    maxHeight: '92%',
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
    paddingBottom: 10,
    gap: 12,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.6,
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
  scrollContent: {
    paddingHorizontal: 20,
    paddingBottom: 20,
    gap: 10,
  },
  sectionLabel: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.inkSecondary,
    marginTop: 2,
  },
  chipRow: {
    flexDirection: 'row',
    gap: 8,
  },
  pillBtn: {
    flex: 1,
    paddingVertical: 8,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    backgroundColor: palette.surface,
    alignItems: 'center',
  },
  pillBtnActive: {
    backgroundColor: palette.ink,
    borderColor: palette.ink,
  },
  pillBtnText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  pillBtnTextActive: {
    color: palette.acid,
  },
  input: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 14,
    paddingVertical: 10,
    fontFamily: fonts.sansBold,
    fontSize: 15,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  quietNote: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    lineHeight: 15,
    color: palette.inkMuted,
  },
  sectionBlock: {
    gap: 9,
    marginTop: 6,
  },
  sectionTitle: {
    fontFamily: fonts.display,
    fontSize: 17,
    letterSpacing: -0.3,
    color: palette.ink,
  },
  compareCard: {
    flexDirection: 'row',
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 13,
    gap: 12,
  },
  compareCol: {
    flex: 1,
    gap: 4,
  },
  compareDivider: {
    width: 1,
    backgroundColor: palette.border,
  },
  compareHead: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginBottom: 2,
  },
  compareRow: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  compareStrong: {
    fontFamily: fonts.sansBold,
    color: palette.ink,
  },
  reasonText: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 17,
    color: palette.inkSecondary,
  },
  taxFreeTag: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.success,
    fontVariant: ['tabular-nums'],
  },
  sleeveBox: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    paddingHorizontal: 14,
  },
  sleeveRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    paddingVertical: 10,
  },
  sleeveDivider: {
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  sleeveCat: {
    flex: 1,
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.ink,
  },
  sleeveNums: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  footer: {
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: Platform.OS === 'ios' ? 30 : 18,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.bg,
  },
});
