import React, { useMemo, useState } from 'react';
import {
  Modal,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import Svg, { Circle } from 'react-native-svg';
import {
  IconClose,
  MoneyText,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS } from '../theme/tokens';
import { triggerSelectionHaptic } from '../utils/haptics';

type CalcType = 'SIP' | 'Lump Sum' | 'Step-Up' | 'Goal' | 'EMI' | 'Retirement' | 'Tax-Harvest';
const CALC_TYPES: CalcType[] = ['SIP', 'Lump Sum', 'Step-Up', 'Goal', 'EMI', 'Retirement', 'Tax-Harvest'];
const INFLATION_CHIPS = [0, 6, 8, 10, 12] as const;

export const CalculatorsSheet: React.FC = () => {
  const { calculatorsOpen, closeCalculators, openProfile } = useWealth();

  const [calcType, setCalcType] = useState<CalcType>('SIP');
  const [monthlyINR, setMonthlyINR] = useState<number>(25000);
  const [ratePct, setRatePct] = useState<number>(14);
  const [years, setYears] = useState<number>(10);
  const [inflationPct, setInflationPct] = useState<number>(6);

  const { investedINR, totalValueINR, estReturnsINR, doubleYears } = useMemo(() => {
    const realRate = Math.max(1, ratePct - inflationPct);
    const r = realRate / 100 / 12;
    const n = years * 12;
    let invested = 0;
    let total = 0;

    if (calcType === 'Lump Sum' || calcType === 'Goal') {
      invested = monthlyINR * 12;
      total = invested * Math.pow(1 + realRate / 100, years);
    } else if (calcType === 'Step-Up') {
      let currentMonthly = monthlyINR;
      for (let y = 0; y < years; y++) {
        for (let m = 0; m < 12; m++) {
          invested += currentMonthly;
          total = (total + currentMonthly) * (1 + r);
        }
        currentMonthly *= 1.1;
      }
    } else if (calcType === 'EMI') {
      const principal = monthlyINR * 100;
      const emi = (principal * r * Math.pow(1 + r, n)) / Math.max(0.0001, Math.pow(1 + r, n) - 1);
      invested = principal;
      total = emi * n;
    } else if (calcType === 'Tax-Harvest') {
      invested = monthlyINR * n;
      const baseTotal = monthlyINR * ((Math.pow(1 + r, n) - 1) / r) * (1 + r);
      const annualTaxAlpha = years * 15625;
      total = baseTotal + annualTaxAlpha;
    } else {
      invested = monthlyINR * n;
      total = monthlyINR * ((Math.pow(1 + r, n) - 1) / r) * (1 + r);
    }

    const roundedTotal = Math.round(total);
    const roundedInvested = Math.round(invested);
    return {
      investedINR: roundedInvested,
      totalValueINR: roundedTotal,
      estReturnsINR: Math.max(0, roundedTotal - roundedInvested),
      doubleYears: Math.max(1, Math.round((72 / realRate) * 10) / 10),
    };
  }, [calcType, monthlyINR, ratePct, years, inflationPct]);

  const investedRatio = totalValueINR > 0 ? Math.min(0.95, investedINR / totalValueINR) : 0.5;
  const ringR = 44;
  const ringC = 2 * Math.PI * ringR;

  return (
    <Modal
      visible={calculatorsOpen}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={closeCalculators}
    >
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>IN-APP WEALTH CALCULATORS</Text>
            <Text style={styles.title}>Plan &amp; Project</Text>
          </View>
          <Pressable onPress={closeCalculators} style={styles.closeBtn}>
            <IconClose size={18} color={TOKENS.colors.textPrimary} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          {/* Calculator Type Chips */}
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
            {CALC_TYPES.map((t) => (
              <Pressable
                key={t}
                onPress={() => {
                  triggerSelectionHaptic();
                  setCalcType(t);
                }}
                style={[styles.chip, calcType === t && styles.chipActive]}
              >
                <Text style={[styles.chipText, calcType === t && styles.chipTextActive]}>{t}</Text>
              </Pressable>
            ))}
          </ScrollView>

          {/* Donut + Total Value Card (Stack Wealth layout) */}
          <SurfaceCard padding={18} style={styles.resultCard}>
            <View style={styles.donutRow}>
              <Svg width={108} height={108}>
                <Circle cx={54} cy={54} r={ringR} stroke={TOKENS.colors.emerald} strokeWidth={14} fill="none" />
                <Circle
                  cx={54}
                  cy={54}
                  r={ringR}
                  stroke={TOKENS.colors.darkCard}
                  strokeWidth={14}
                  strokeDasharray={`${ringC * investedRatio} ${ringC}`}
                  fill="none"
                  rotation={-90}
                  origin="54, 54"
                />
              </Svg>
              <View style={{ flex: 1, gap: 4 }}>
                <Text style={styles.cardLabel}>PROJECTED CORPUS ({calcType})</Text>
                <MoneyText amount={totalValueINR} style={styles.totalAmount} />
                <Text style={styles.doubleLine}>
                  Wealth doubles every ~{doubleYears} yrs (real)
                </Text>
              </View>
            </View>

            <View style={styles.splitRow}>
              <View>
                <Text style={styles.splitLabel}>Invested</Text>
                <MoneyText amount={investedINR} style={styles.splitVal} />
              </View>
              <View style={{ alignItems: 'flex-end' }}>
                <Text style={styles.splitLabel}>Est. Returns</Text>
                <MoneyText amount={estReturnsINR} style={[styles.splitVal, { color: TOKENS.colors.emerald }]} />
              </View>
            </View>
          </SurfaceCard>

          {/* Numeric Inputs + Quick Steppers */}
          <SurfaceCard padding={16} style={styles.inputsCard}>
            <View style={styles.inputRow}>
              <Text style={styles.inputLabel}>
                {calcType === 'Lump Sum' ? 'Annualized Base (₹)' : 'Monthly Amount (₹)'}
              </Text>
              <TextInput
                value={String(monthlyINR)}
                onChangeText={(t) => setMonthlyINR(Math.max(1000, Number(t.replace(/\D/g, '')) || 0))}
                keyboardType="number-pad"
                style={[styles.numInput, TABULAR_NUMS]}
              />
            </View>
            <View style={styles.stepperRow}>
              {[-5000, +5000, +10000].map((d) => (
                <Pressable
                  key={d}
                  onPress={() => setMonthlyINR((v) => Math.max(1000, v + d))}
                  style={styles.stepBtn}
                >
                  <Text style={styles.stepBtnText}>{d > 0 ? `+₹${d / 1000}k` : `-₹${Math.abs(d) / 1000}k`}</Text>
                </Pressable>
              ))}
            </View>

            <View style={styles.inputRow}>
              <Text style={styles.inputLabel}>Expected Return (% p.a.)</Text>
              <TextInput
                value={String(ratePct)}
                onChangeText={(t) => setRatePct(Math.min(30, Math.max(4, Number(t.replace(/\D/g, '')) || 4)))}
                keyboardType="number-pad"
                style={[styles.numInput, TABULAR_NUMS]}
              />
            </View>

            <View style={styles.inputRow}>
              <Text style={styles.inputLabel}>Horizon (Years)</Text>
              <TextInput
                value={String(years)}
                onChangeText={(t) => setYears(Math.min(35, Math.max(1, Number(t.replace(/\D/g, '')) || 1)))}
                keyboardType="number-pad"
                style={[styles.numInput, TABULAR_NUMS]}
              />
            </View>

            <Text style={styles.inputLabel}>Inflation Adjustment</Text>
            <View style={styles.chipRow}>
              {INFLATION_CHIPS.map((inf) => (
                <Pressable
                  key={inf}
                  onPress={() => {
                    triggerSelectionHaptic();
                    setInflationPct(inf);
                  }}
                  style={[styles.chip, inflationPct === inf && styles.chipActive]}
                >
                  <Text style={[styles.chipText, inflationPct === inf && styles.chipTextActive]}>
                    {inf === 0 ? 'Nominal' : `${inf}%`}
                  </Text>
                </Pressable>
              ))}
            </View>

            <StatusPill label="Illustrative formula · Verify assumptions before investing" tone="neutral" />
          </SurfaceCard>
        </ScrollView>

        {/* Pinned Bottom Consult Bar (Stack Wealth style) */}
        <View style={styles.pinnedBar}>
          <View style={{ flex: 1 }}>
            <Text style={styles.pinnedTitle}>Need a tailored plan?</Text>
            <Text style={styles.pinnedSub}>Fee-only · Next free slots: Tomorrow 12:30, 15:30</Text>
          </View>
          <Pressable
            onPress={() => {
              closeCalculators();
              openProfile();
            }}
            style={styles.pinnedBtn}
          >
            <Text style={styles.pinnedBtnText}>Consult</Text>
          </Pressable>
        </View>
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
  scroll: { padding: 20, paddingBottom: 100, gap: 14 },
  chipRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 999, backgroundColor: TOKENS.colors.groupedFill },
  chipActive: { backgroundColor: TOKENS.colors.darkCard },
  chipText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.textSecondary },
  chipTextActive: { color: TOKENS.colors.chartreuse },
  resultCard: { gap: 14 },
  donutRow: { flexDirection: 'row', alignItems: 'center', gap: 16 },
  cardLabel: { fontSize: 10, fontWeight: '700', letterSpacing: 0.8, color: TOKENS.colors.textSecondary },
  totalAmount: { fontSize: 24, fontWeight: '700', color: TOKENS.colors.textPrimary },
  doubleLine: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.emerald },
  splitRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
  splitLabel: { fontSize: 11, color: TOKENS.colors.textSecondary },
  splitVal: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary, marginTop: 2 },
  inputsCard: { gap: 10 },
  inputRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 10 },
  inputLabel: { fontSize: 13, fontWeight: '600', color: TOKENS.colors.textPrimary },
  numInput: {
    width: 110,
    height: 40,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    paddingHorizontal: 10,
    textAlign: 'right',
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  stepperRow: { flexDirection: 'row', gap: 8 },
  stepBtn: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  stepBtnText: { fontSize: 11, fontWeight: '700', color: TOKENS.colors.textPrimary },
  pinnedBar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
    backgroundColor: TOKENS.colors.canvas,
  },
  pinnedTitle: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary },
  pinnedSub: { fontSize: 11, color: TOKENS.colors.textSecondary },
  pinnedBtn: {
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: TOKENS.colors.darkCard,
  },
  pinnedBtnText: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.chartreuse },
});
