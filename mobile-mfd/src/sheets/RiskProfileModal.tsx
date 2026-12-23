import React, { useState } from 'react';
import {
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { useMfd } from '../context/MfdContext';
import { MFD_BASKETS, RISK_QUESTIONS, scoreToBasketId } from '../lib/mfdConfig';
import { fonts, palette, radius } from '../theme/tokens';
import { CheckCircleIcon, CloseIcon } from '../components/Icons';
import { AppButton, Pill } from '../components/Primitives';

export const RiskProfileModal: React.FC = () => {
  const { riskModalOpen, setRiskModalOpen, riskProfile, saveRiskProfile } = useMfd();
  const [answers, setAnswers] = useState<Record<string, number>>(riskProfile.answers || {});
  const [saving, setSaving] = useState(false);

  const answeredCount = RISK_QUESTIONS.filter((q) => answers[q.id] !== undefined).length;
  const totalScore = RISK_QUESTIONS.reduce(
    (sum, q) => sum + (answers[q.id] ?? 0),
    0
  );
  const allAnswered = answeredCount === RISK_QUESTIONS.length;
  const previewBasketId = scoreToBasketId(totalScore || 10);
  const previewBasket = MFD_BASKETS.find((b) => b.id === previewBasketId) || MFD_BASKETS[1];

  const handleSave = async () => {
    if (!allAnswered) return;
    setSaving(true);
    try {
      const horizonScore = answers.horizon ?? 2;
      const drawdownScore = answers.drawdown ?? 2;
      await saveRiskProfile({
        basketId: previewBasketId,
        score: totalScore,
        horizonLabel:
          horizonScore === 1
            ? 'Under 3 years'
            : horizonScore === 2
            ? '3 – 7 years'
            : '7+ years',
        drawdownComfortLabel:
          drawdownScore === 1
            ? 'Prefer lower volatility'
            : drawdownScore === 2
            ? 'Hold steady through dips'
            : 'Add capital on pullbacks',
        completedAt: new Date().toLocaleDateString('en-IN', {
          day: 'numeric',
          month: 'short',
          year: 'numeric',
        }),
        answers,
      });
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
      setRiskModalOpen(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      visible={riskModalOpen}
      animationType="slide"
      transparent
      onRequestClose={() => setRiskModalOpen(false)}
    >
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Pill label={`STEP ${answeredCount} OF ${RISK_QUESTIONS.length}`} tone="acid" />
              <Text style={styles.title}>Mutual Fund Risk Profile</Text>
            </View>
            <Pressable
              onPress={() => setRiskModalOpen(false)}
              hitSlop={10}
              style={styles.closeBtn}
            >
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingBottom: 18 }}>
            <Text style={styles.copy}>
              Answer five quick questions to match your investment horizon and
              volatility comfort to one of our three Regular Growth mutual fund
              baskets.
            </Text>

            {RISK_QUESTIONS.map((q, idx) => (
              <View key={q.id} style={styles.qBlock}>
                <Text style={styles.qLabel}>
                  {idx + 1}. {q.prompt}
                </Text>
                <View style={styles.optionStack}>
                  {q.options.map((opt) => {
                    const selected = answers[q.id] === opt.score;
                    return (
                      <Pressable
                        key={opt.label}
                        onPress={() => {
                          Haptics.selectionAsync().catch(() => {});
                          setAnswers((prev) => ({ ...prev, [q.id]: opt.score }));
                        }}
                        style={[
                          styles.option,
                          selected && styles.optionSelected,
                        ]}
                      >
                        <Text
                          style={[
                            styles.optionText,
                            selected && styles.optionTextSelected,
                          ]}
                        >
                          {opt.label}
                        </Text>
                        {selected ? <CheckCircleIcon size={17} color={palette.ink} /> : null}
                      </Pressable>
                    );
                  })}
                </View>
              </View>
            ))}

            {allAnswered ? (
              <View style={styles.previewBox}>
                <Text style={styles.previewEyebrow}>MATCHED MF BASKET</Text>
                <Text style={styles.previewName}>{previewBasket.name}</Text>
                <Text style={styles.previewSub}>
                  {previewBasket.planLabel} · {previewBasket.horizon}
                </Text>
              </View>
            ) : null}

            <AppButton
              label={
                allAnswered
                  ? `Save ${previewBasket.name} Profile`
                  : `Answer ${RISK_QUESTIONS.length - answeredCount} more to save`
              }
              variant={allAnswered ? 'acid' : 'outline'}
              disabled={!allAnswered}
              loading={saving}
              onPress={handleSave}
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
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: Platform.OS === 'ios' ? 30 : 20,
    maxHeight: '90%',
  },
  handle: {
    alignSelf: 'center',
    width: 40,
    height: 4,
    borderRadius: 99,
    backgroundColor: palette.borderStrong,
    marginBottom: 14,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 12,
    marginBottom: 10,
  },
  title: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 24,
    color: palette.ink,
    marginTop: 8,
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
  copy: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
    marginBottom: 16,
  },
  qBlock: {
    marginBottom: 16,
  },
  qLabel: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
    marginBottom: 8,
    lineHeight: 19,
  },
  optionStack: {
    gap: 7,
  },
  option: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.sm,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  optionSelected: {
    backgroundColor: palette.acid,
    borderColor: palette.ink,
  },
  optionText: {
    fontFamily: fonts.sans,
    fontSize: 13,
    color: palette.inkSecondary,
    flex: 1,
    paddingRight: 8,
  },
  optionTextSelected: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
  previewBox: {
    backgroundColor: palette.ink,
    borderRadius: radius.md,
    padding: 16,
    marginBottom: 14,
  },
  previewEyebrow: {
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.8,
    color: palette.acid,
  },
  previewName: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 24,
    color: palette.surface,
    marginTop: 4,
  },
  previewSub: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#CFD7CE',
    marginTop: 2,
  },
});
