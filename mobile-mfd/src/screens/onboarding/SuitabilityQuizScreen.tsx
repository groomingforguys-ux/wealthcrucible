import React, { useEffect, useRef, useState } from 'react';
import {
  Animated,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  type LayoutChangeEvent,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import {
  DRAWDOWN_OPTIONS,
  EMERGENCY_OPTIONS,
  EXPERIENCE_OPTIONS,
  HORIZON_OPTIONS,
  INCOME_OPTIONS,
  SUITABILITY_GOALS,
} from '../../lib/mfdConfig';
import { formatInr } from '../../lib/format';
import { EASE_OUT, SPRING_SMOOTH, useReduceMotion } from '../../lib/motion';
import { fonts, palette, radius } from '../../theme/tokens';
import type { SuitabilityDraft } from '../../types';
import { CheckIcon } from '../../components/Icons';
import { AppButton } from '../../components/Primitives';
import {
  FadeInView,
  SlidingSegmentedControl,
  SpringPressable,
} from '../../components/Motion';

interface SuitabilityQuizScreenProps {
  draft: SuitabilityDraft;
  onChangeDraft: (next: SuitabilityDraft) => void;
  onBackToWelcome: () => void;
  onComplete: (finalDraft: SuitabilityDraft) => void;
}

const TOTAL_Q = 7;

export const SuitabilityQuizScreen: React.FC<SuitabilityQuizScreenProps> = ({
  draft,
  onChangeDraft,
  onBackToWelcome,
  onComplete,
}) => {
  const reduceMotion = useReduceMotion();
  const [step, setStep] = useState(1);
  const directionRef = useRef<1 | -1>(1);
  const slideAnim = useRef(new Animated.Value(1)).current;
  const [trackW, setTrackW] = useState(0);
  const progressAnim = useRef(new Animated.Value(1 / TOTAL_Q)).current;

  useEffect(() => {
    if (reduceMotion) {
      slideAnim.setValue(1);
      progressAnim.setValue(step / TOTAL_Q);
      return;
    }
    slideAnim.setValue(0);
    Animated.spring(slideAnim, {
      toValue: 1,
      ...SPRING_SMOOTH,
    }).start();

    Animated.spring(progressAnim, {
      toValue: step / TOTAL_Q,
      ...SPRING_SMOOTH,
    }).start();
  }, [step, reduceMotion, slideAnim, progressAnim]);

  const pulse = () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
  };

  const handleBack = () => {
    pulse();
    if (step > 1) {
      directionRef.current = -1;
      setStep((s) => s - 1);
    } else {
      onBackToWelcome();
    }
  };

  const advance = (nextDraft?: SuitabilityDraft) => {
    const active = nextDraft || draft;
    if (step < TOTAL_Q) {
      directionRef.current = 1;
      setStep((s) => s + 1);
    } else {
      onComplete(active);
    }
  };

  const toggleGoal = (goal: string) => {
    pulse();
    const exists = draft.goals.includes(goal);
    if (exists) {
      onChangeDraft({
        ...draft,
        goals: draft.goals.filter((g) => g !== goal),
      });
      return;
    }
    if (draft.goals.length >= 3) return;
    onChangeDraft({
      ...draft,
      goals: [...draft.goals, goal],
    });
  };

  const canContinue = () => {
    if (step === 1) return draft.goals.length >= 1;
    if (step === 2) return Boolean(draft.horizon);
    if (step === 3) return draft.sipInr >= 500 || draft.lumpsumInr >= 5000;
    if (step === 4) return Boolean(draft.incomeStability);
    if (step === 5) return Boolean(draft.emergencyReserve);
    if (step === 6) return Boolean(draft.drawdownComfort);
    if (step === 7) return Boolean(draft.experience);
    return false;
  };

  return (
    <View style={styles.root}>
      <View style={styles.topBar}>
        <Pressable onPress={handleBack} style={styles.backBtn}>
          <Text style={styles.backText}>← Back</Text>
        </Pressable>
        <Text style={styles.counter}>
          Step {step} of {TOTAL_Q}
        </Text>
      </View>
      <View
        style={styles.progressTrack}
        onLayout={(e: LayoutChangeEvent) => {
          const w = e.nativeEvent.layout.width;
          if (w > 0 && w !== trackW) setTrackW(w);
        }}
      >
        {trackW > 0 ? (
          <Animated.View
            style={[
              styles.progressFill,
              {
                width: trackW,
                transform: [
                  {
                    translateX: progressAnim.interpolate({
                      inputRange: [0, 1],
                      outputRange: [-trackW, 0],
                    }),
                  },
                ],
              },
            ]}
          />
        ) : null}
      </View>

      <ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <Animated.View
          style={{
            opacity: slideAnim,
            transform: [
              {
                translateX: slideAnim.interpolate({
                  inputRange: [0, 1],
                  outputRange: [reduceMotion ? 0 : directionRef.current * 28, 0],
                }),
              },
            ],
          }}
        >
        {step === 1 && (
          <View style={styles.block}>
            <Text style={styles.question}>
              What are you building toward?
            </Text>
            <Text style={styles.micro}>
              Pick 1 to 3 things that matter most to you right now.
            </Text>
            <View style={styles.chipWrap}>
              {SUITABILITY_GOALS.map((goal) => {
                const selected = draft.goals.includes(goal);
                return (
                  <SpringPressable
                    key={goal}
                    onPress={() => toggleGoal(goal)}
                    contentStyle={[styles.chip, selected && styles.chipSelected]}
                  >
                    <Text
                      style={[
                        styles.chipText,
                        selected && styles.chipTextSelected,
                      ]}
                    >
                      {goal}
                    </Text>
                  </SpringPressable>
                );
              })}
            </View>
          </View>
        )}

        {step === 2 && (
          <View style={styles.block}>
            <Text style={styles.question}>
              When will you need most of this money?
            </Text>
            <Text style={styles.micro}>
              Helps match equity exposure to your timeline so you are not forced
              to redeem during a downturn.
            </Text>
            <View style={styles.optionStack}>
              {HORIZON_OPTIONS.map((opt, idx) => {
                const selected = draft.horizon === opt.id;
                return (
                  <FadeInView key={opt.id} delay={idx * 35} offsetY={8} duration={210}>
                    <SpringPressable
                      onPress={() => {
                        const next = { ...draft, horizon: opt.id };
                        onChangeDraft(next);
                        setTimeout(() => advance(next), 220);
                      }}
                      contentStyle={[styles.optionCard, selected && styles.optionSelected]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.optionLabel}>{opt.label}</Text>
                        <Text style={styles.optionSub}>{opt.sub}</Text>
                      </View>
                      {selected ? (
                        <View style={styles.checkBadge}>
                          <CheckIcon size={12} color={palette.ink} strokeWidth={2.8} />
                        </View>
                      ) : null}
                    </SpringPressable>
                  </FadeInView>
                );
              })}
            </View>
          </View>
        )}

        {step === 3 && (
          <View style={styles.block}>
            <Text style={styles.question}>
              How much are you planning to invest?
            </Text>
            <Text style={styles.micro}>
              Used to illustrate compounding projections and size your mutual
              fund categories cleanly.
            </Text>

            <SlidingSegmentedControl
              options={[
                { value: 'SIP', label: 'Monthly SIP' },
                { value: 'Lumpsum', label: 'Lumpsum' },
                { value: 'Both', label: 'Both' },
              ]}
              value={draft.investmentMode}
              onChange={(m) => onChangeDraft({ ...draft, investmentMode: m })}
              style={{ marginTop: 4 }}
            />

            {(draft.investmentMode === 'SIP' || draft.investmentMode === 'Both') && (
              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>
                  Monthly SIP ({formatInr(draft.sipInr)} / mo)
                </Text>
                <TextInput
                  value={String(draft.sipInr || '')}
                  onChangeText={(txt) =>
                    onChangeDraft({
                      ...draft,
                      sipInr: Number(txt.replace(/[^0-9]/g, '')) || 0,
                    })
                  }
                  keyboardType="numeric"
                  placeholder="25000"
                  placeholderTextColor={palette.inkMuted}
                  style={styles.numInput}
                />
                <View style={styles.presetRow}>
                  {[10000, 25000, 50000, 100000].map((v) => (
                    <Pressable
                      key={v}
                      onPress={() => {
                        pulse();
                        onChangeDraft({ ...draft, sipInr: v });
                      }}
                      style={[
                        styles.presetChip,
                        draft.sipInr === v && styles.presetActive,
                      ]}
                    >
                      <Text
                        style={[
                          styles.presetText,
                          draft.sipInr === v && { color: palette.acid },
                        ]}
                      >
                        {formatInr(v, true)}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              </View>
            )}

            {(draft.investmentMode === 'Lumpsum' || draft.investmentMode === 'Both') && (
              <View style={styles.inputGroup}>
                <Text style={styles.inputLabel}>
                  Initial Lumpsum ({formatInr(draft.lumpsumInr)})
                </Text>
                <TextInput
                  value={String(draft.lumpsumInr || '')}
                  onChangeText={(txt) =>
                    onChangeDraft({
                      ...draft,
                      lumpsumInr: Number(txt.replace(/[^0-9]/g, '')) || 0,
                    })
                  }
                  keyboardType="numeric"
                  placeholder="100000"
                  placeholderTextColor={palette.inkMuted}
                  style={styles.numInput}
                />
                <View style={styles.presetRow}>
                  {[50000, 100000, 500000, 1000000].map((v) => (
                    <Pressable
                      key={v}
                      onPress={() => {
                        pulse();
                        onChangeDraft({ ...draft, lumpsumInr: v });
                      }}
                      style={[
                        styles.presetChip,
                        draft.lumpsumInr === v && styles.presetActive,
                      ]}
                    >
                      <Text
                        style={[
                          styles.presetText,
                          draft.lumpsumInr === v && { color: palette.acid },
                        ]}
                      >
                        {formatInr(v, true)}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              </View>
            )}
          </View>
        )}

        {step === 4 && (
          <View style={styles.block}>
            <Text style={styles.question}>How steady is your monthly income?</Text>
            <Text style={styles.micro}>
              Helps ensure your mutual fund allocation matches your cash-flow
              resilience.
            </Text>
            <View style={styles.optionStack}>
              {INCOME_OPTIONS.map((opt, idx) => {
                const selected = draft.incomeStability === opt.id;
                return (
                  <FadeInView key={opt.id} delay={idx * 35} offsetY={8} duration={210}>
                    <SpringPressable
                      onPress={() => {
                        const next = { ...draft, incomeStability: opt.id };
                        onChangeDraft(next);
                        setTimeout(() => advance(next), 220);
                      }}
                      contentStyle={[styles.optionCard, selected && styles.optionSelected]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.optionLabel}>{opt.label}</Text>
                        <Text style={styles.optionSub}>{opt.sub}</Text>
                      </View>
                      {selected ? (
                        <View style={styles.checkBadge}>
                          <CheckIcon size={12} color={palette.ink} strokeWidth={2.8} />
                        </View>
                      ) : null}
                    </SpringPressable>
                  </FadeInView>
                );
              })}
            </View>
          </View>
        )}

        {step === 5 && (
          <View style={styles.block}>
            <Text style={styles.question}>
              How large is your emergency reserve outside mutual funds?
            </Text>
            <Text style={styles.micro}>
              A liquid reserve protects your long-term equity holdings from
              unexpected expenses.
            </Text>
            <View style={styles.optionStack}>
              {EMERGENCY_OPTIONS.map((opt, idx) => {
                const selected = draft.emergencyReserve === opt.id;
                return (
                  <FadeInView key={opt.id} delay={idx * 35} offsetY={8} duration={210}>
                    <SpringPressable
                      onPress={() => {
                        const next = { ...draft, emergencyReserve: opt.id };
                        onChangeDraft(next);
                        setTimeout(() => advance(next), 220);
                      }}
                      contentStyle={[styles.optionCard, selected && styles.optionSelected]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.optionLabel}>{opt.label}</Text>
                        <Text style={styles.optionSub}>{opt.sub}</Text>
                      </View>
                      {selected ? (
                        <View style={styles.checkBadge}>
                          <CheckIcon size={12} color={palette.ink} strokeWidth={2.8} />
                        </View>
                      ) : null}
                    </SpringPressable>
                  </FadeInView>
                );
              })}
            </View>
          </View>
        )}

        {step === 6 && (
          <View style={styles.block}>
            <Text style={styles.question}>
              If your balance fell 20% in a bad year, what would you actually do?
            </Text>
            <Text style={styles.micro}>
              Be honest — there is no right answer here.
            </Text>
            <View style={styles.optionStack}>
              {DRAWDOWN_OPTIONS.map((opt, idx) => {
                const selected = draft.drawdownComfort === opt.id;
                return (
                  <FadeInView key={opt.id} delay={idx * 35} offsetY={8} duration={210}>
                    <SpringPressable
                      onPress={() => {
                        const next = { ...draft, drawdownComfort: opt.id };
                        onChangeDraft(next);
                        setTimeout(() => advance(next), 220);
                      }}
                      contentStyle={[styles.optionCard, selected && styles.optionSelected]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.optionLabel}>{opt.label}</Text>
                        <Text style={styles.optionSub}>{opt.sub}</Text>
                      </View>
                      {selected ? (
                        <View style={styles.checkBadge}>
                          <CheckIcon size={12} color={palette.ink} strokeWidth={2.8} />
                        </View>
                      ) : null}
                    </SpringPressable>
                  </FadeInView>
                );
              })}
            </View>
          </View>
        )}

        {step === 7 && (
          <View style={styles.block}>
            <Text style={styles.question}>
              What is your prior experience with mutual funds?
            </Text>
            <Text style={styles.micro}>
              Determines how broadly we diversify across core, mid-cap, and
              small-cap mutual fund categories.
            </Text>
            <View style={styles.optionStack}>
              {EXPERIENCE_OPTIONS.map((opt, idx) => {
                const selected = draft.experience === opt.id;
                return (
                  <FadeInView key={opt.id} delay={idx * 35} offsetY={8} duration={210}>
                    <SpringPressable
                      onPress={() => {
                        const next = { ...draft, experience: opt.id };
                        onChangeDraft(next);
                        setTimeout(() => advance(next), 220);
                      }}
                      contentStyle={[styles.optionCard, selected && styles.optionSelected]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text style={styles.optionLabel}>{opt.label}</Text>
                        <Text style={styles.optionSub}>{opt.sub}</Text>
                      </View>
                      {selected ? (
                        <View style={styles.checkBadge}>
                          <CheckIcon size={12} color={palette.ink} strokeWidth={2.8} />
                        </View>
                      ) : null}
                    </SpringPressable>
                  </FadeInView>
                );
              })}
            </View>
          </View>
        )}
        </Animated.View>
      </ScrollView>

      <View style={styles.footer}>
        <AppButton
          label={step === TOTAL_Q ? 'See My Matched Basket' : 'Continue'}
          variant="primary"
          disabled={!canContinue()}
          onPress={() => advance()}
        />
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: palette.bg,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 18,
    paddingTop: 12,
    paddingBottom: 10,
  },
  backBtn: {
    paddingVertical: 4,
    paddingRight: 10,
  },
  backText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  counter: {
    fontFamily: fonts.monoMedium,
    fontSize: 12,
    color: palette.inkMuted,
    fontVariant: ['tabular-nums'],
  },
  progressTrack: {
    height: 3,
    backgroundColor: palette.surfaceMuted,
    width: '100%',
  },
  progressFill: {
    height: '100%',
    backgroundColor: palette.ink,
  },
  scroll: {
    flex: 1,
  },
  content: {
    padding: 22,
    paddingBottom: 30,
  },
  block: {
    gap: 14,
  },
  question: {
    fontFamily: fonts.displayBold,
    fontSize: 28,
    lineHeight: 33,
    letterSpacing: -0.8,
    color: palette.ink,
  },
  micro: {
    fontFamily: fonts.sans,
    fontSize: 13.5,
    lineHeight: 20,
    color: palette.inkSecondary,
  },
  chipWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
    marginTop: 6,
  },
  chip: {
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    backgroundColor: palette.surface,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  chipSelected: {
    backgroundColor: palette.surfaceTint,
    borderColor: palette.ink,
  },
  chipText: {
    fontFamily: fonts.sansMedium,
    fontSize: 13.5,
    color: palette.inkSecondary,
  },
  chipTextSelected: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
  optionStack: {
    gap: 10,
    marginTop: 6,
  },
  optionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 16,
  },
  optionSelected: {
    backgroundColor: palette.surfaceTint,
    borderColor: palette.ink,
  },
  checkBadge: {
    width: 22,
    height: 22,
    borderRadius: 11,
    backgroundColor: palette.acid,
    borderWidth: 1,
    borderColor: palette.acidDark,
    alignItems: 'center',
    justifyContent: 'center',
  },
  optionLabel: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 14.5,
    color: palette.ink,
  },
  optionSub: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    lineHeight: 18,
    color: palette.inkSecondary,
    marginTop: 2,
  },
  modeRow: {
    flexDirection: 'row',
    gap: 8,
    backgroundColor: palette.surfaceMuted,
    borderRadius: radius.sm,
    padding: 4,
    marginTop: 4,
  },
  modeChip: {
    flex: 1,
    paddingVertical: 10,
    borderRadius: radius.xs,
    alignItems: 'center',
  },
  modeChipActive: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  modeText: {
    fontFamily: fonts.sansMedium,
    fontSize: 13,
    color: palette.inkSecondary,
  },
  modeTextActive: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
  inputGroup: {
    gap: 8,
    marginTop: 6,
  },
  inputLabel: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  numInput: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fonts.monoMedium,
    fontSize: 16,
    color: palette.ink,
  },
  presetRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  presetChip: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.pill,
    paddingHorizontal: 12,
    paddingVertical: 7,
  },
  presetActive: {
    backgroundColor: palette.ink,
    borderColor: palette.ink,
  },
  presetText: {
    fontFamily: fonts.monoMedium,
    fontSize: 11.5,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  footer: {
    paddingHorizontal: 22,
    paddingTop: 10,
    paddingBottom: 22,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    backgroundColor: palette.bg,
  },
});
