import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import {
  computeSuitabilityResult,
  MFD_ARN,
  MFD_ROLE_LABEL,
} from '../../lib/mfdConfig';
import { formatInr } from '../../lib/format';
import { STAGGER_MS } from '../../lib/motion';
import { fonts, palette, radius } from '../../theme/tokens';
import type { SuitabilityDraft } from '../../types';
import { CheckCircleIcon, LockIcon, ShieldIcon } from '../../components/Icons';
import { AppButton, Card } from '../../components/Primitives';
import { AnimatedNumber, FadeInView, ScoreRing } from '../../components/Motion';

interface BasketRevealScreenProps {
  draft: SuitabilityDraft;
  onContinue: () => void;
  onRetake: () => void;
}

export const BasketRevealScreen: React.FC<BasketRevealScreenProps> = ({
  draft,
  onContinue,
  onRetake,
}) => {
  const [calculating, setCalculating] = useState(true);
  const result = computeSuitabilityResult(draft);

  useEffect(() => {
    const t = setTimeout(() => setCalculating(false), 800);
    return () => clearTimeout(t);
  }, []);

  if (calculating) {
    return (
      <View style={styles.calcScreen}>
        <ActivityIndicator size="small" color={palette.ink} />
        <Text style={styles.calcTitle}>Matching your mutual fund basket...</Text>
        <Text style={styles.calcSub}>
          Checking horizon, drawdown comfort, and liquidity cushion.
        </Text>
      </View>
    );
  }

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <FadeInView delay={0}>
        <View>
          <Text style={styles.headline}>
            Your matched basket is {result.basket.name}.
          </Text>
          <Text style={styles.subline}>
            {result.basket.planLabel} · Suitability score {result.score}/100
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS}>
        <View style={styles.heroCard}>
          <View style={styles.heroTop}>
            <View style={{ flex: 1 }}>
              <Text style={styles.basketName}>{result.basket.name} Basket</Text>
              <Text style={styles.basketMeta}>
                {result.basket.riskProfile} · {result.basket.horizon}
              </Text>
            </View>
            <ScoreRing score={result.score} size={66} strokeWidth={5} />
          </View>

          <View style={styles.barTrack}>
            {result.basket.allocation.map((a, idx) => (
              <View
                key={a.label}
                style={{
                  flex: a.pct,
                  height: '100%',
                  backgroundColor:
                    idx === 0
                      ? palette.acid
                      : idx === 1
                      ? palette.bronze
                      : '#647962',
                }}
              />
            ))}
          </View>

          <View style={styles.allocList}>
            {result.basket.allocation.map((a) => (
              <View key={a.label} style={styles.allocRow}>
                <Text style={styles.allocLabel}>{a.label}</Text>
                <Text style={styles.allocPct}>{a.pct}%</Text>
              </View>
            ))}
          </View>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 2}>
        <Card style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Your profile summary</Text>
          <View style={styles.summaryRow}>
            <Text style={styles.summaryKey}>Horizon</Text>
            <Text style={styles.summaryVal}>{result.horizonLabel}</Text>
          </View>
          <View style={styles.summaryRow}>
            <Text style={styles.summaryKey}>Goal</Text>
            <Text style={styles.summaryVal}>
              {draft.goals[0] || 'Wealth creation'}
            </Text>
          </View>
          <View style={styles.summaryRow}>
            <Text style={styles.summaryKey}>Review</Text>
            <Text style={styles.summaryVal}>
              {result.basket.rebalanceCadence.replace(' drift review', '')}
            </Text>
          </View>
        </Card>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 3}>
        <Card style={styles.sectionCard}>
          <Text style={styles.sectionTitle}>Funds in this basket</Text>
          {result.basket.schemes.map((s) => (
            <View key={s.name} style={styles.schemeRow}>
              <View style={{ flex: 1, gap: 5 }}>
                <Text style={styles.schemeName}>{s.category}</Text>
                <View style={styles.lockedSchemeRow}>
                  <LockIcon size={12} color={palette.inkMuted} />
                  <View style={styles.blurBar} />
                  <View style={styles.blurBarShort} />
                </View>
              </View>
              <Text style={styles.schemePct}>{s.weightPct}%</Text>
            </View>
          ))}
          <Text style={styles.unlockNote}>
            Exact Regular Growth schemes unlock after your onboarding call &amp; KYC.
          </Text>
        </Card>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 4}>
        <Card style={styles.projCard}>
          <Text style={styles.sectionTitle}>Illustrative compounding projection</Text>
          <Text style={styles.projSub}>
            Based on {draft.investmentMode === 'Lumpsum' ? `${formatInr(draft.lumpsumInr)} lumpsum` : draft.investmentMode === 'SIP' ? `${formatInr(draft.sipInr)}/mo SIP` : `${formatInr(draft.sipInr)}/mo SIP + ${formatInr(draft.lumpsumInr)}`} at an illustrative {result.assumedRatePct}% p.a.
          </Text>
          <View style={styles.projGrid}>
            <View style={styles.projBox}>
              <Text style={styles.projLabel}>5 Years</Text>
              <AnimatedNumber
                value={result.projected5Y}
                formatter={(v) => formatInr(v, true)}
                style={styles.projVal}
                delay={0.22}
                duration={0.8}
              />
            </View>
            <View style={styles.projBox}>
              <Text style={styles.projLabel}>10 Years</Text>
              <AnimatedNumber
                value={result.projected10Y}
                formatter={(v) => formatInr(v, true)}
                style={styles.projVal}
                delay={0.3}
                duration={0.9}
              />
            </View>
          </View>
          <Text style={styles.footnote}>
            Illustrative only, not guaranteed. Mutual Fund investments are subject
            to market risks, read all scheme related documents carefully.
          </Text>
        </Card>
      </FadeInView>

      <View style={styles.trustCard}>
        <ShieldIcon size={18} color={palette.ink} />
        <Text selectable style={styles.trustText}>
          Curated &amp; reviewed by Amrita · {MFD_ROLE_LABEL}
          {MFD_ARN ? ` · ${MFD_ARN}` : ''}
        </Text>
      </View>

      <View style={{ gap: 10 }}>
        <AppButton
          label="Start Investing in This Basket"
          variant="acid"
          onPress={onContinue}
        />
        <AppButton
          label="Adjust Answers"
          variant="outline"
          onPress={onRetake}
        />
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  calcScreen: {
    flex: 1,
    backgroundColor: palette.bg,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    gap: 10,
  },
  calcTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 22,
    color: palette.ink,
    marginTop: 4,
  },
  calcSub: {
    fontFamily: fonts.sans,
    fontSize: 13,
    color: palette.inkSecondary,
    textAlign: 'center',
  },
  screen: {
    flex: 1,
    backgroundColor: palette.bg,
  },
  content: {
    padding: 20,
    paddingBottom: 32,
    gap: 14,
  },
  headline: {
    fontFamily: fonts.displayBold,
    fontSize: 28,
    letterSpacing: -0.8,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sans,
    fontSize: 13,
    color: palette.inkSecondary,
    marginTop: 3,
    fontVariant: ['tabular-nums'],
  },
  heroCard: {
    backgroundColor: palette.ink,
    borderRadius: radius.lg,
    padding: 18,
    gap: 14,
  },
  heroTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 10,
  },
  basketName: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 24,
    color: palette.surface,
  },
  basketMeta: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#C7CFC6',
    marginTop: 2,
  },
  scoreBox: {
    alignItems: 'flex-end',
  },
  scoreVal: {
    fontFamily: fonts.monoMedium,
    fontSize: 22,
    color: palette.acid,
    fontVariant: ['tabular-nums'],
  },
  scoreMax: {
    fontFamily: fonts.mono,
    fontSize: 10.5,
    color: '#9BA69A',
  },
  barTrack: {
    flexDirection: 'row',
    height: 10,
    borderRadius: 99,
    overflow: 'hidden',
    gap: 2,
  },
  allocList: {
    gap: 6,
  },
  allocRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 10,
  },
  allocLabel: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#DFE5DE',
    flex: 1,
  },
  allocPct: {
    fontFamily: fonts.monoMedium,
    fontSize: 12,
    color: palette.acid,
    fontVariant: ['tabular-nums'],
  },
  sectionCard: {
    gap: 10,
  },
  sectionTitle: {
    fontFamily: fonts.display,
    fontSize: 18,
    letterSpacing: -0.4,
    color: palette.ink,
  },
  summaryRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    borderTopWidth: 1,
    borderTopColor: palette.border,
    paddingTop: 9,
  },
  summaryKey: {
    fontFamily: fonts.sans,
    fontSize: 13,
    color: palette.inkMuted,
  },
  summaryVal: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
  },
  bulletRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 9,
  },
  bulletText: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
  },
  schemeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    paddingTop: 9,
  },
  schemeName: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
  },
  schemeCat: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 2,
  },
  schemePct: {
    fontFamily: fonts.monoMedium,
    fontSize: 13,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  lockedSchemeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  blurBar: {
    height: 8,
    width: 112,
    borderRadius: 4,
    backgroundColor: palette.surfaceMuted,
  },
  blurBarShort: {
    height: 8,
    width: 44,
    borderRadius: 4,
    backgroundColor: palette.border,
  },
  unlockNote: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16,
    color: palette.inkMuted,
    marginTop: 4,
  },
  projCard: {
    backgroundColor: palette.surfaceTint,
    gap: 10,
  },
  projSub: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    lineHeight: 18,
    color: palette.inkSecondary,
  },
  projGrid: {
    flexDirection: 'row',
    gap: 10,
  },
  projBox: {
    flex: 1,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.sm,
    padding: 12,
  },
  projLabel: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  projVal: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.6,
    color: palette.ink,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  footnote: {
    fontFamily: fonts.sans,
    fontSize: 11,
    lineHeight: 16,
    color: palette.inkMuted,
  },
  trustCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
  },
  trustText: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 17,
    color: palette.inkSecondary,
  },
});
