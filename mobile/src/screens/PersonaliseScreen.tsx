import React, { useState } from 'react';
import { ActivityIndicator, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { AccentGold, PrimaryAction } from '../components/Buttons';
import { IconCheck, IconDiamond, IconLock, IconShield, IconTriangle } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { personalizePortfolio } from '../lib/api';
import { formatINR } from '../lib/format';
import { CARD, COLORS, FONTS, RADIUS, SPACING, TYPE } from '../theme';
import { PersonaliseResult } from '../types';

interface PersonaliseScreenProps {
  excludedTickers: string[];
  onExcludedTickersChange: (tickers: string[]) => void;
  onApplyPersonalised: (result: PersonaliseResult) => void;
  onOpenCommittee: () => void;
}

const MANDATES: {
  id: 'SHIELD' | 'CORE' | 'EDGE';
  name: string;
  tagline: string;
  cadence: string;
  Icon: typeof IconShield;
}[] = [
  {
    id: 'SHIELD',
    name: 'Sikka SHIELD',
    tagline: 'Capital preservation & volatility damping (45% Equity / 40% Debt / 15% Gold)',
    cadence: '30 Days',
    Icon: IconShield,
  },
  {
    id: 'CORE',
    name: 'Sikka CORE',
    tagline: 'Multi-factor institutional compounders (70% Equity / 20% Debt / 10% Gold)',
    cadence: '30 Days',
    Icon: IconDiamond,
  },
  {
    id: 'EDGE',
    name: 'Sikka EDGE',
    tagline: 'Concentrated asymmetric alpha & momentum (85% Equity / 10% Debt / 5% Gold)',
    cadence: '14 Days',
    Icon: IconTriangle,
  },
];

const CAPITAL_PRESETS = [
  { label: '₹5L', value: 500000 },
  { label: '₹15L', value: 1500000 },
  { label: '₹25L', value: 2500000 },
  { label: '₹50L', value: 5000000 },
  { label: '₹1Cr', value: 10000000 },
  { label: '₹5Cr', value: 50000000 },
];

const TAX_BRACKETS: ('0%' | '20%' | '30%')[] = ['0%', '20%', '30%'];
const ESOP_SUGGESTIONS = ['TCS', 'INFY', 'HDFCBANK', 'RELIANCE', 'WIPRO'];

export const PersonaliseScreen: React.FC<PersonaliseScreenProps> = ({
  excludedTickers,
  onExcludedTickersChange,
  onApplyPersonalised,
  onOpenCommittee,
}) => {
  const [mandate, setMandate] = useState<'SHIELD' | 'CORE' | 'EDGE'>('CORE');
  const [capital, setCapital] = useState<number>(2500000);
  const [taxBracket, setTaxBracket] = useState<'0%' | '20%' | '30%'>('30%');
  const [customTicker, setCustomTicker] = useState('');
  const [isSynthesizing, setIsSynthesizing] = useState(false);
  const [result, setResult] = useState<PersonaliseResult | null>(null);

  const toggleTicker = (ticker: string) => {
    if (excludedTickers.includes(ticker)) {
      onExcludedTickersChange(excludedTickers.filter((t) => t !== ticker));
    } else {
      onExcludedTickersChange([...excludedTickers, ticker]);
    }
  };

  const addCustomTicker = () => {
    const clean = customTicker.trim().toUpperCase();
    if (clean && !excludedTickers.includes(clean)) {
      onExcludedTickersChange([...excludedTickers, clean]);
      setCustomTicker('');
    }
  };

  const handleSynthesize = async () => {
    setIsSynthesizing(true);
    const res = await personalizePortfolio({
      mandate,
      capital,
      taxBracket,
      excludedTickers,
    });
    setResult(res);
    setIsSynthesizing(false);
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <ScreenIntro
        eyebrow="SEBI RA personalisation studio"
        title="Build your sovereign mandate"
        sub="Select your risk mandate, target corpus, tax slab, and employer ESOP lockouts. Our quadratic knapsack solver builds whole-share Demat tickets."
      />

      {/* 1. Mandate Selector */}
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>1. Select mandate</Text>
        <View style={styles.mandateList}>
          {MANDATES.map((m) => {
            const active = mandate === m.id;
            const Icon = m.Icon;
            return (
              <PressScale
                key={m.id}
                style={[styles.mandateCard, active && styles.mandateCardActive]}
                onPress={() => setMandate(m.id)}
              >
                <View style={styles.mandateTop}>
                  <View style={styles.mandateNameRow}>
                    <Icon size={14} color={active ? COLORS.goldDark : COLORS.sage} />
                    <Text style={styles.mandateName}>{m.name}</Text>
                    {active && (
                      <View style={styles.activePill}>
                        <Text style={styles.activePillText}>Selected</Text>
                      </View>
                    )}
                  </View>
                  <Text style={styles.cadenceText}>{m.cadence}</Text>
                </View>
                <Text style={styles.mandateTagline}>{m.tagline}</Text>
              </PressScale>
            );
          })}
        </View>
      </View>

      {/* 2. Target Capital & Tax Bracket */}
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>2. Capital & tax slab</Text>
        <Text style={styles.fieldLabel}>Target deployment corpus</Text>
        <View style={styles.chipsWrap}>
          {CAPITAL_PRESETS.map((p) => {
            const active = capital === p.value;
            return (
              <PressScale
                key={p.label}
                style={[styles.pill, active && styles.pillActive]}
                onPress={() => setCapital(p.value)}
              >
                <Text style={[styles.pillText, active && styles.pillTextActive]}>
                  {p.label}
                </Text>
              </PressScale>
            );
          })}
        </View>

        <Text style={[styles.fieldLabel, { marginTop: 12 }]}>Marginal income tax bracket</Text>
        <View style={styles.chipsWrap}>
          {TAX_BRACKETS.map((b) => {
            const active = taxBracket === b;
            return (
              <PressScale
                key={b}
                style={[styles.pill, active && styles.pillActive]}
                onPress={() => setTaxBracket(b)}
              >
                <Text style={[styles.pillText, active && styles.pillTextActive]}>
                  {b} Slab
                </Text>
              </PressScale>
            );
          })}
        </View>
      </View>

      {/* 3. Employer ESOP & Stock Lockout */}
      <View style={styles.card}>
        <Text style={styles.sectionTitle}>3. Employer ESOP & stock lockout</Text>
        <Text style={styles.sectionSub}>
          Tap to exclude concentrated employer stock or restricted tickers. Weights redistribute automatically.
        </Text>

        <View style={styles.chipsWrap}>
          {Array.from(new Set([...ESOP_SUGGESTIONS, ...excludedTickers])).map((ticker) => {
            const locked = excludedTickers.includes(ticker);
            return (
              <PressScale
                key={ticker}
                style={[styles.esopChip, locked && styles.esopChipLocked]}
                onPress={() => toggleTicker(ticker)}
              >
                <IconLock size={11} color={locked ? COLORS.goldDark : COLORS.dim} />
                <Text style={[styles.esopText, locked && styles.esopTextLocked]}>
                  {ticker}
                </Text>
              </PressScale>
            );
          })}
        </View>

        <View style={styles.inputRow}>
          <TextInput
            style={styles.textInput}
            placeholder="Lock custom ticker (e.g. HCLTECH)"
            placeholderTextColor={COLORS.dim}
            value={customTicker}
            onChangeText={setCustomTicker}
            autoCapitalize="characters"
          />
          <PressScale style={styles.addBtn} onPress={addCustomTicker}>
            <Text style={styles.addBtnText}>Lock</Text>
          </PressScale>
        </View>
      </View>

      <PrimaryAction
        label={isSynthesizing ? 'Solving optimal weights…' : 'Synthesise personalised portfolio'}
        onPress={handleSynthesize}
        loading={isSynthesizing}
      />

      {/* Live Output Manifest */}
      {isSynthesizing && (
        <View style={styles.loadingCard}>
          <ActivityIndicator size="small" color={COLORS.gold} />
          <Text style={styles.loadingText}>
            Running SEBI suitability gate & integer-share QP solver…
          </Text>
        </View>
      )}

      {result && !isSynthesizing && (
        <View style={styles.resultCard}>
          <View style={styles.resultHead}>
            <View style={{ flex: 1 }}>
              <Text style={styles.resultEyebrow}>
                {result.live ? 'Live quant synthesis' : 'Simulated synthesis (offline)'}
              </Text>
              <Text style={styles.resultTitle}>{result.mandate_title}</Text>
            </View>
            <View style={styles.verifiedBadge}>
              <IconCheck size={10} color={COLORS.emerald} />
              <Text style={styles.verifiedText}>{result.suitability.risk_profile}</Text>
            </View>
          </View>

          <Text style={styles.resultDesc}>{result.mandate_desc}</Text>

          {/* Allocation breakdown */}
          <View style={styles.allocTrack}>
            <View style={[styles.allocFill, { width: `${result.allocation.equity_pct}%`, backgroundColor: COLORS.emerald }]} />
            <View style={[styles.allocFill, { width: `${result.allocation.debt_pct}%`, backgroundColor: COLORS.gold }]} />
            <View style={[styles.allocFill, { width: `${result.allocation.gold_pct}%`, backgroundColor: COLORS.sage }]} />
          </View>
          <View style={styles.allocLegend}>
            <Text style={styles.legendText}>
              Equity {result.allocation.equity_pct}% ({formatINR(result.allocation.equity_inr)})
            </Text>
            <Text style={styles.legendText}>
              Debt {result.allocation.debt_pct}%
            </Text>
            <Text style={styles.legendText}>
              Gold {result.allocation.gold_pct}%
            </Text>
          </View>

          {/* Backtest & Fee Metrics */}
          <View style={styles.metricsGrid}>
            <View style={styles.metricBox}>
              <Text style={styles.metricVal}>
                {result.published_metrics?.cagr_5y_pct ? `+${result.published_metrics.cagr_5y_pct}%` : '—'}
              </Text>
              <Text style={styles.metricLabel}>5Y CAGR</Text>
            </View>
            <View style={styles.metricBox}>
              <Text style={styles.metricVal}>
                {result.published_metrics?.sharpe_ratio ?? '—'}
              </Text>
              <Text style={styles.metricLabel}>Sharpe</Text>
            </View>
            <View style={styles.metricBox}>
              <Text style={[styles.metricVal, { color: COLORS.emerald }]}>
                {result.published_metrics?.max_drawdown_pct ? `${result.published_metrics.max_drawdown_pct}%` : '—'}
              </Text>
              <Text style={styles.metricLabel}>Max DD</Text>
            </View>
            <View style={styles.metricBox}>
              <Text style={[styles.metricVal, { color: COLORS.goldDark }]}>
                {result.fee_disclosure ? formatINR(result.fee_disclosure.annual_fee_inr) : '—'}
              </Text>
              <Text style={styles.metricLabel}>Flat fee/yr</Text>
            </View>
          </View>

          {/* Whole-share Manifest */}
          <Text style={styles.manifestTitle}>
            Whole-share Demat manifest ({result.equity_buys.length} scrips)
          </Text>
          {result.equity_buys.slice(0, 8).map((item, idx) => (
            <View
              key={item.ticker}
              style={[styles.buyRow, idx !== Math.min(result.equity_buys.length, 8) - 1 && styles.rowBorder]}
            >
              <View style={{ flex: 1 }}>
                <Text style={styles.buyTicker}>{item.ticker}</Text>
                <Text style={styles.buyName}>{item.name}</Text>
              </View>
              <View style={{ alignItems: 'flex-end' }}>
                <Text style={styles.buyVal}>{formatINR(item.allocated_inr)}</Text>
                <Text style={styles.buyQty}>
                  {item.shares} sh @ {formatINR(item.cmp_inr)}
                </Text>
              </View>
            </View>
          ))}

          <AccentGold
            label="Apply to command center"
            onPress={() => onApplyPersonalised(result)}
            style={{ marginTop: 14 }}
          />
        </View>
      )}

      <PressScale style={styles.committeeLinkCard} onPress={onOpenCommittee}>
        <Text style={styles.committeeLinkTitle}>Inspect AI committee & stress defense →</Text>
        <Text style={styles.committeeLinkSub}>
          View how the 6-model committee protects against macro shocks.
        </Text>
      </PressScale>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.cream },
  content: { padding: SPACING.md, gap: SPACING.md, paddingBottom: 40 },
  card: { ...CARD },
  sectionTitle: { ...TYPE.section, marginBottom: 8 },
  sectionSub: { ...TYPE.caption, marginBottom: 10 },
  fieldLabel: { ...TYPE.label, marginBottom: 8 },
  mandateList: { gap: 10 },
  mandateCard: {
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    borderRadius: RADIUS.md,
    padding: 12,
  },
  mandateCardActive: {
    backgroundColor: COLORS.surface,
    borderColor: COLORS.gold,
    borderWidth: 1.5,
  },
  mandateTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 4,
  },
  mandateNameRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  mandateName: { fontFamily: FONTS.serif, fontSize: 16, color: COLORS.green },
  activePill: {
    backgroundColor: COLORS.goldTint,
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    paddingHorizontal: 6,
    paddingVertical: 1,
    borderRadius: RADIUS.pill,
  },
  activePillText: {
    fontFamily: FONTS.sansBold,
    fontSize: 8.5,
    color: COLORS.goldDark,
    textTransform: 'uppercase',
  },
  cadenceText: { fontFamily: FONTS.sansMedium, fontSize: 10.5, color: COLORS.dim },
  mandateTagline: { ...TYPE.caption, lineHeight: 16 },
  chipsWrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  pill: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: RADIUS.pill,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    backgroundColor: COLORS.surface,
  },
  pillActive: { backgroundColor: COLORS.green, borderColor: COLORS.green },
  pillText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 12,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  pillTextActive: { color: COLORS.inverse },
  esopChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: RADIUS.pill,
    borderWidth: 1,
    borderColor: COLORS.line,
    backgroundColor: COLORS.surfaceSoft,
  },
  esopChipLocked: {
    backgroundColor: COLORS.goldTint,
    borderColor: COLORS.goldBorder,
  },
  esopText: { fontFamily: FONTS.sansSemibold, fontSize: 11, color: COLORS.muted },
  esopTextLocked: { color: COLORS.goldDark },
  inputRow: { flexDirection: 'row', gap: 8, marginTop: 12 },
  textInput: {
    flex: 1,
    height: 42,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    fontFamily: FONTS.sansMedium,
    fontSize: 13,
    color: COLORS.green,
  },
  addBtn: {
    backgroundColor: COLORS.green,
    paddingHorizontal: 18,
    justifyContent: 'center',
    borderRadius: RADIUS.pill,
  },
  addBtnText: { fontFamily: FONTS.sansSemibold, fontSize: 12, color: COLORS.inverse },
  loadingCard: {
    ...CARD,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  loadingText: { ...TYPE.caption, color: COLORS.body },
  resultCard: {
    ...CARD,
    borderTopWidth: 1.5,
    borderTopColor: COLORS.goldBorder,
  },
  resultHead: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: 8,
    marginBottom: 6,
  },
  resultEyebrow: { ...TYPE.eyebrow, color: COLORS.goldDark, marginBottom: 2 },
  resultTitle: { ...TYPE.title, fontSize: 17 },
  verifiedBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: COLORS.emeraldSoft,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: RADIUS.pill,
  },
  verifiedText: { fontFamily: FONTS.sansSemibold, fontSize: 9.5, color: COLORS.emerald },
  resultDesc: { ...TYPE.caption, marginBottom: 12 },
  allocTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 4,
    overflow: 'hidden',
    marginBottom: 8,
  },
  allocFill: { height: '100%' },
  allocLegend: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 14,
  },
  legendText: {
    fontFamily: FONTS.sansMedium,
    fontSize: 10.5,
    color: COLORS.body,
    fontVariant: ['tabular-nums'],
  },
  metricsGrid: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: COLORS.surfaceSoft,
    borderRadius: RADIUS.sm,
    padding: 10,
    marginBottom: 14,
  },
  metricBox: { alignItems: 'center', flex: 1 },
  metricVal: { ...TYPE.metricSm, fontSize: 14, marginBottom: 2 },
  metricLabel: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 8.5,
    color: COLORS.dim,
    textTransform: 'uppercase',
    letterSpacing: 0.4,
  },
  manifestTitle: { ...TYPE.section, fontSize: 14.5, marginBottom: 6 },
  buyRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 9,
  },
  rowBorder: { borderBottomWidth: 1, borderBottomColor: COLORS.line },
  buyTicker: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  buyName: { fontFamily: FONTS.sans, fontSize: 11, color: COLORS.dim },
  buyVal: {
    fontFamily: FONTS.serifRegular,
    fontSize: 14,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  },
  buyQty: {
    fontFamily: FONTS.sans,
    fontSize: 10.5,
    color: COLORS.dim,
    fontVariant: ['tabular-nums'],
  },
  committeeLinkCard: {
    ...CARD,
    backgroundColor: COLORS.surfaceSoft,
  },
  committeeLinkTitle: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13,
    color: COLORS.goldDark,
    marginBottom: 2,
  },
  committeeLinkSub: { ...TYPE.caption },
});
