import React, { useMemo, useState } from 'react';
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
  IconArrowRight,
  IconCheck,
  IconClose,
  IconShield,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS } from '../theme/tokens';
import { RiskProfileResult } from '../types';
import { triggerImpactHaptic, triggerSelectionHaptic, triggerSuccessHaptic } from '../utils/haptics';

interface QuestionSpec {
  id: string;
  prompt: string;
  options: { label: string; score: number; hint: string }[];
}

const QUESTIONS: QuestionSpec[] = [
  {
    id: 'horizon',
    prompt: 'How long can you keep this capital invested without touching it?',
    options: [
      { label: '1 – 3 Years', score: 1, hint: 'Near-term goal or capital preservation' },
      { label: '3 – 5 Years', score: 2, hint: 'Medium-term compounding' },
      { label: '5 – 10 Years', score: 3, hint: 'Full market cycle horizon' },
      { label: '10+ Years', score: 4, hint: 'Long-term generational compounding' },
    ],
  },
  {
    id: 'drawdown',
    prompt: 'If your portfolio drops 15% in a market correction, what do you do?',
    options: [
      { label: 'Exit to safety', score: 1, hint: 'Prefer low volatility over high upside' },
      { label: 'Wait calmly', score: 2, hint: 'Hold through temporary dips' },
      { label: 'Rebalance in', score: 3, hint: 'Add to quality winners systematically' },
      { label: 'Deploy extra cash', score: 4, hint: 'Treat drawdowns as opportunity' },
    ],
  },
  {
    id: 'income',
    prompt: 'How stable is your primary monthly cash flow?',
    options: [
      { label: 'Variable / Seasonal', score: 1, hint: 'Keep larger debt & liquid buffer' },
      { label: 'Moderate stability', score: 2, hint: 'Balanced equity & sovereign gold' },
      { label: 'Steady salaried / retainer', score: 3, hint: 'Supports consistent SIPs' },
      { label: 'High surplus + reserves', score: 4, hint: 'Can absorb equity volatility' },
    ],
  },
  {
    id: 'emergency',
    prompt: 'How many months of expenses do you hold in liquid cash or FDs?',
    options: [
      { label: 'Under 3 months', score: 1, hint: 'Prioritize liquidity first' },
      { label: '3 – 6 months', score: 2, hint: 'Standard cushion in place' },
      { label: '6 – 12 months', score: 3, hint: 'Strong safety reserve' },
      { label: '12+ months', score: 4, hint: 'Ample runway for long equity' },
    ],
  },
  {
    id: 'experience',
    prompt: 'What is your experience with direct equities and mutual funds?',
    options: [
      { label: 'First-time investor', score: 1, hint: 'Start with buffered allocation' },
      { label: '1 – 3 years SIPs', score: 2, hint: 'Comfortable with index & core' },
      { label: '3 – 7 years active', score: 3, hint: 'Familiar with market cycles' },
      { label: '7+ years / Multi-asset', score: 4, hint: 'Seasoned across cycles' },
    ],
  },
  {
    id: 'objective',
    prompt: 'What matters most for this SikkaWealth mandate?',
    options: [
      { label: 'Beat FDs with low risk', score: 1, hint: 'Capital cushion + steady yield' },
      { label: 'Steady 15–18% compounding', score: 2, hint: 'Core compounders + gold hedge' },
      { label: 'Outperform Nifty 50', score: 3, hint: 'Disciplined active tilt' },
      { label: 'Maximize long-term alpha', score: 4, hint: 'High-conviction momentum' },
    ],
  },
  {
    id: 'tax',
    prompt: 'How important is annual Section 112A LTCG tax-harvesting to you?',
    options: [
      { label: 'Not sure yet', score: 1, hint: 'Keep turnover minimal' },
      { label: 'Nice to have', score: 2, hint: 'Quarterly drift checks' },
      { label: 'Important every FY', score: 3, hint: 'Use ₹1.25L LTCG exemption fully' },
      { label: 'Critical priority', score: 4, hint: 'Lot-level tax-alpha optimization' },
    ],
  },
];

function computeResult(answers: number[]): RiskProfileResult {
  const total = answers.reduce((a, b) => a + b, 0);
  const pct = Math.round((total / (QUESTIONS.length * 4)) * 100);
  if (pct < 48) {
    return {
      tier: 'Conservative',
      score: pct,
      recommendedBasket: 'SHIELD',
      rationale: 'You prioritize drawdown protection and near-term liquidity. Sikka SHIELD caps equity exposure and pairs short debt with sovereign gold.',
      healthVerdict: '88% healthy · Shift excess cash into SHIELD debt/gold',
      answers,
    };
  }
  if (pct < 76) {
    return {
      tier: 'Balanced',
      score: pct,
      recommendedBasket: 'CORE',
      rationale: 'Your horizon and drawdown comfort suit Sikka CORE—compounding quality Indian equities cushioned by sovereign gold and short debt.',
      healthVerdict: '88% healthy · 2 tax-lot actions ready this quarter',
      answers,
    };
  }
  return {
    tier: 'Aggressive',
    score: pct,
    recommendedBasket: 'EDGE',
    rationale: 'Your 7+ year runway and strong liquidity buffer support Sikka EDGE—rules-based momentum rotation with trailing drawdown guardrails.',
    healthVerdict: '91% healthy · Momentum regime aligned with your horizon',
    answers,
  };
}

export const RiskProfileSheet: React.FC = () => {
  const {
    riskProfileOpen,
    closeRiskProfile,
    riskProfile,
    previousRiskProfile,
    saveRiskProfile,
    setActiveStrategy,
    openBasketDetailSheet,
  } = useWealth();

  const [mode, setMode] = useState<'result' | 'quiz'>('result');
  const [stepIdx, setStepIdx] = useState<number>(0);
  const [draftAnswers, setDraftAnswers] = useState<number[]>(riskProfile.answers);

  const q = QUESTIONS[stepIdx] ?? QUESTIONS[0];

  const previewDiff = useMemo(() => {
    if (!previousRiskProfile) return null;
    return `${previousRiskProfile.tier} (${previousRiskProfile.recommendedBasket}) → ${riskProfile.tier} (${riskProfile.recommendedBasket})`;
  }, [previousRiskProfile, riskProfile]);

  const handleSelectOption = (score: number) => {
    triggerSelectionHaptic();
    const next = [...draftAnswers];
    next[stepIdx] = score;
    setDraftAnswers(next);
  };

  const handleNext = () => {
    triggerImpactHaptic('light');
    if (stepIdx < QUESTIONS.length - 1) {
      setStepIdx((i) => i + 1);
    } else {
      const result = computeResult(draftAnswers);
      saveRiskProfile(result);
      triggerSuccessHaptic();
      setMode('result');
      setStepIdx(0);
    }
  };

  return (
    <Modal
      visible={riskProfileOpen}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={closeRiskProfile}
    >
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>RISK PROFILE &amp; PORTFOLIO REVIEW</Text>
            <Text style={styles.title}>
              {mode === 'result' ? 'Your Wealth Fit' : `Question ${stepIdx + 1} of ${QUESTIONS.length}`}
            </Text>
          </View>
          <Pressable
            onPress={closeRiskProfile}
            style={styles.closeBtn}
            accessibilityLabel="Close risk profile"
          >
            <IconClose size={18} color={TOKENS.colors.textPrimary} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          {mode === 'result' ? (
            <>
              {/* Scripbox-style 1-line Portfolio Health Verdict */}
              <SurfaceCard style={styles.verdictCard}>
                <View style={styles.verdictRow}>
                  <IconShield size={18} color={TOKENS.colors.emerald} />
                  <Text style={styles.verdictText}>{riskProfile.healthVerdict}</Text>
                </View>
              </SurfaceCard>

              {/* Result Tier & Recommended Basket */}
              <SurfaceCard style={styles.resultCard}>
                <View style={styles.resultTopRow}>
                  <StatusPill label={riskProfile.tier.toUpperCase()} tone="emerald" />
                  <Text style={[styles.scoreLabel, TABULAR_NUMS]}>Score {riskProfile.score}/100</Text>
                </View>

                <Text style={styles.recHeadline}>
                  Recommended: Sikka {riskProfile.recommendedBasket}
                </Text>
                <Text style={styles.rationale}>{riskProfile.rationale}</Text>

                {previewDiff && (
                  <View style={styles.compareBox}>
                    <Text style={styles.compareLabel}>RETAKE COMPARISON</Text>
                    <Text style={styles.compareText}>{previewDiff}</Text>
                  </View>
                )}

                <View style={styles.actionsRow}>
                  <Pressable
                    onPress={() => {
                      triggerImpactHaptic('medium');
                      setActiveStrategy(`Sikka ${riskProfile.recommendedBasket}`);
                      closeRiskProfile();
                      openBasketDetailSheet(riskProfile.recommendedBasket);
                    }}
                    style={styles.primaryBtn}
                  >
                    <Text style={styles.primaryBtnText}>
                      Review Sikka {riskProfile.recommendedBasket}
                    </Text>
                    <IconArrowRight size={16} color={TOKENS.colors.textInverse} />
                  </Pressable>

                  <Pressable
                    onPress={() => {
                      setDraftAnswers(riskProfile.answers);
                      setStepIdx(0);
                      setMode('quiz');
                    }}
                    style={styles.secondaryBtn}
                  >
                    <Text style={styles.secondaryBtnText}>Retake &amp; Compare</Text>
                  </Pressable>
                </View>
              </SurfaceCard>

              {/* Dezerv-style 2 short client quotes */}
              <Text style={styles.quotesHeading}>HOW INVESTORS USE THIS</Text>
              <SurfaceCard style={styles.quoteCard}>
                <Text style={styles.quoteBody}>
                  &ldquo;Reviewing my existing holdings against CORE showed where I was over-concentrated in IT.&rdquo;
                </Text>
                <Text style={styles.quoteAuthor}>Rohan M. · VP Engineering, Bengaluru</Text>
              </SurfaceCard>
              <SurfaceCard style={styles.quoteCard}>
                <Text style={styles.quoteBody}>
                  &ldquo;Retaking the quiz after my bonus shifted my target seamlessly without selling long-term lots.&rdquo;
                </Text>
                <Text style={styles.quoteAuthor}>Ananya I. · Founder, Mumbai</Text>
              </SurfaceCard>
            </>
          ) : (
            <>
              {/* Progress Bar */}
              <View style={styles.progressTrack}>
                <View
                  style={[
                    styles.progressFill,
                    { width: `${Math.round(((stepIdx + 1) / QUESTIONS.length) * 100)}%` },
                  ]}
                />
              </View>

              <Text style={styles.questionPrompt}>{q.prompt}</Text>

              <View style={styles.optionsList}>
                {q.options.map((opt) => {
                  const selected = draftAnswers[stepIdx] === opt.score;
                  return (
                    <Pressable
                      key={opt.label}
                      onPress={() => handleSelectOption(opt.score)}
                      style={[styles.optionCard, selected && styles.optionCardSelected]}
                    >
                      <View style={styles.optionLeft}>
                        <Text style={[styles.optionLabel, selected && styles.optionLabelSelected]}>
                          {opt.label}
                        </Text>
                        <Text style={styles.optionHint}>{opt.hint}</Text>
                      </View>
                      {selected && <IconCheck size={18} color={TOKENS.colors.emerald} />}
                    </Pressable>
                  );
                })}
              </View>

              <View style={styles.quizNav}>
                <Pressable
                  onPress={() => {
                    if (stepIdx > 0) setStepIdx((i) => i - 1);
                    else setMode('result');
                  }}
                  style={styles.secondaryBtn}
                >
                  <Text style={styles.secondaryBtnText}>
                    {stepIdx > 0 ? 'Back' : 'Cancel'}
                  </Text>
                </Pressable>
                <Pressable onPress={handleNext} style={[styles.primaryBtn, { flex: 1 }]}>
                  <Text style={styles.primaryBtnText}>
                    {stepIdx < QUESTIONS.length - 1 ? 'Next question' : 'See my recommendation'}
                  </Text>
                  <IconArrowRight size={16} color={TOKENS.colors.textInverse} />
                </Pressable>
              </View>
            </>
          )}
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
  eyebrow: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 10,
    letterSpacing: 1.1,
    color: TOKENS.colors.textSecondary,
  },
  title: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 22,
    color: TOKENS.colors.textPrimary,
    marginTop: 2,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: { padding: 20, paddingBottom: 40, gap: 14 },
  verdictCard: {
    padding: 14,
    backgroundColor: TOKENS.colors.emeraldSoft,
    borderColor: TOKENS.colors.emeraldBorder,
  },
  verdictRow: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  verdictText: {
    flex: 1,
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 13,
    color: TOKENS.colors.emerald,
  },
  resultCard: { padding: 18, gap: 10 },
  resultTopRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  scoreLabel: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  recHeadline: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 24,
    color: TOKENS.colors.textPrimary,
    marginTop: 4,
  },
  rationale: {
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 14,
    lineHeight: 20,
    color: TOKENS.colors.textSecondary,
  },
  compareBox: {
    padding: 12,
    borderRadius: 10,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  compareLabel: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 10,
    letterSpacing: 0.8,
    color: TOKENS.colors.textSecondary,
  },
  compareText: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 13,
    color: TOKENS.colors.textPrimary,
    marginTop: 2,
  },
  actionsRow: { marginTop: 8, gap: 10 },
  primaryBtn: {
    minHeight: 46,
    borderRadius: 12,
    backgroundColor: TOKENS.colors.darkCard,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    paddingHorizontal: 16,
  },
  primaryBtnText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    color: TOKENS.colors.textInverse,
  },
  secondaryBtn: {
    minHeight: 44,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 16,
  },
  secondaryBtnText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 13,
    color: TOKENS.colors.textPrimary,
  },
  quotesHeading: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 11,
    letterSpacing: 0.9,
    color: TOKENS.colors.textSecondary,
    marginTop: 6,
  },
  quoteCard: { padding: 14 },
  quoteBody: {
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textPrimary,
  },
  quoteAuthor: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 11,
    color: TOKENS.colors.textSecondary,
    marginTop: 6,
  },
  progressTrack: {
    height: 6,
    borderRadius: 3,
    backgroundColor: TOKENS.colors.groupedFill,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    backgroundColor: TOKENS.colors.emerald,
  },
  questionPrompt: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 22,
    lineHeight: 28,
    color: TOKENS.colors.textPrimary,
    marginTop: 6,
  },
  optionsList: { gap: 10, marginTop: 6 },
  optionCard: {
    padding: 15,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    backgroundColor: TOKENS.colors.card,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  optionCardSelected: {
    borderColor: TOKENS.colors.emerald,
    backgroundColor: TOKENS.colors.emeraldSoft,
  },
  optionLeft: { flex: 1 },
  optionLabel: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 15,
    color: TOKENS.colors.textPrimary,
  },
  optionLabelSelected: { color: TOKENS.colors.emerald },
  optionHint: {
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
    marginTop: 2,
  },
  quizNav: { flexDirection: 'row', gap: 10, marginTop: 10 },
});
