import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from 'react-native';
import {
  IconArrowRight,
  IconCheck,
  IconClose,
  IconFaceId,
  IconPlus,
  IconShield,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { CURATED_BASKETS } from '../services/wealthApi';
import { CARD_SHADOW, TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import {
  BrokerId,
  DrawdownOption,
  HorizonOption,
  TaxSlabOption,
} from '../types';
import { formatINR } from '../utils/format';
import {
  triggerImpactHaptic,
  triggerSelectionHaptic,
  triggerSuccessHaptic,
} from '../utils/haptics';

type OnboardingScreen = 1 | 2 | 3 | 4 | 5;
type WizardQuestion = 1 | 2 | 3 | 4 | 5;

const MIN_CORPUS = 500_000;
const MAX_CORPUS = 20_000_000;

const HORIZON_CHOICES: { value: HorizonOption; subtitle: string }[] = [
  { value: '3–5 Yrs', subtitle: 'Balanced liquidity with steady compounding' },
  { value: '5–10 Yrs', subtitle: 'Optimal equity-gold cycle capture' },
  { value: '10+ Yrs', subtitle: 'Long-horizon wealth compounding' },
];

const DRAWDOWN_CHOICES: { value: DrawdownOption; subtitle: string }[] = [
  { value: 'Conservative', subtitle: 'Prioritize capital preservation (-6% to -8% max)' },
  { value: 'Balanced', subtitle: 'Cushioned growth with sovereign gold & debt' },
  { value: 'Growth', subtitle: 'Higher equity tilt for asymmetric compounding' },
];

const CORPUS_PRESETS: { label: string; value: number }[] = [
  { label: '₹10L', value: 1_000_000 },
  { label: '₹25L', value: 2_500_000 },
  { label: '₹50L', value: 5_000_000 },
  { label: '₹1 Cr', value: 10_000_000 },
  { label: '₹2 Cr', value: 20_000_000 },
];

const TAX_SLAB_CHOICES: { value: TaxSlabOption; subtitle: string }[] = [
  { value: '20%', subtitle: 'Standard slab · Sec 112A LTCG optimization' },
  { value: '30%', subtitle: 'High bracket · Prioritize ₹1.25L tax-free reset' },
  { value: '30% + Surcharge', subtitle: 'UHNI bracket · Strict STCG avoidance' },
];

const ESOP_OPTIONS = ['INFY', 'TCS', 'WIPRO', 'RELIANCE', 'HDFCBANK'];

const BROKERS: { id: BrokerId; subtitle: string; depository: string }[] = [
  { id: 'Zerodha', subtitle: 'Kite Connect · Instant OAuth', depository: 'CDSL' },
  { id: 'Dhan', subtitle: 'DhanHQ · Zero-Fee Demat Sync', depository: 'CDSL' },
  { id: 'Angel One', subtitle: 'SmartAPI · Whole-Share Execution', depository: 'CDSL' },
  { id: 'Upstox', subtitle: 'Upstox Pro · Direct Demat', depository: 'CDSL / NSDL' },
];

export const OnboardingFlow: React.FC = () => {
  const {
    onboardingOpen,
    closeOnboarding,
    requireFaceId,
    setRequireFaceId,
    buildMode,
    setBuildMode,
    activeStrategy,
    setActiveStrategy,
    activeBroker,
    setActiveBroker,
    mandate,
    updateMandate,
    kycState,
    updateKycState,
    openRiskProfile,
  } = useWealth();

  const [screen, setScreen] = useState<OnboardingScreen>(1);
  const [wizardStep, setWizardStep] = useState<WizardQuestion>(1);
  const [selectedBasketId, setSelectedBasketId] = useState<'SHIELD' | 'CORE' | 'EDGE'>('CORE');
  const [chosenBroker, setChosenBroker] = useState<BrokerId>(activeBroker);

  const handleClose = () => {
    triggerSelectionHaptic();
    closeOnboarding();
  };

  const handleBack = () => {
    triggerSelectionHaptic();
    if (screen === 3 && wizardStep > 1) {
      setWizardStep((prev) => (prev - 1) as WizardQuestion);
      return;
    }
    if (screen === 4 && buildMode === 'curated') {
      setScreen(2);
      return;
    }
    if (screen > 1) {
      setScreen((prev) => (prev - 1) as OnboardingScreen);
    }
  };

  const handlePickCurated = () => {
    triggerSelectionHaptic();
    setBuildMode('curated');
    const basket = CURATED_BASKETS.find((b) => b.id === selectedBasketId) ?? CURATED_BASKETS[1];
    setActiveStrategy(basket.name);
    setScreen(4);
  };

  const handlePickPersonalized = () => {
    triggerSelectionHaptic();
    setBuildMode('personalized');
    setActiveStrategy('Custom 1-of-1');
    setWizardStep(1);
    setScreen(3);
  };

  const handleWizardNext = () => {
    triggerSelectionHaptic();
    if (wizardStep < 5) {
      setWizardStep((prev) => (prev + 1) as WizardQuestion);
    } else {
      setScreen(4);
    }
  };

  const handleStepCorpus = (delta: number) => {
    triggerImpactHaptic('light');
    const next = Math.min(MAX_CORPUS, Math.max(MIN_CORPUS, mandate.corpusINR + delta));
    updateMandate({ corpusINR: next });
  };

  const toggleEsopTicker = (ticker: string) => {
    triggerSelectionHaptic();
    const exists = mandate.excludedTickers.includes(ticker);
    updateMandate({
      excludedTickers: exists
        ? mandate.excludedTickers.filter((t) => t !== ticker)
        : [...mandate.excludedTickers, ticker],
    });
  };

  const handleCompleteOnboarding = () => {
    triggerSuccessHaptic();
    setActiveBroker(chosenBroker);
    if (buildMode === 'personalized') {
      setActiveStrategy('Custom 1-of-1');
    }
    closeOnboarding();
    setScreen(1);
    setWizardStep(1);
  };

  const activeBasket =
    CURATED_BASKETS.find((b) => b.id === selectedBasketId) ?? CURATED_BASKETS[1];

  const blueprintEquity =
    buildMode === 'curated' ? activeBasket.allocation.equity : mandate.equityPct;
  const blueprintGold =
    buildMode === 'curated' ? activeBasket.allocation.gold : mandate.goldPct;
  const blueprintDebt =
    buildMode === 'curated' ? activeBasket.allocation.debt : mandate.debtPct;
  const blueprintRiskProfile =
    buildMode === 'curated' ? activeBasket.riskTag : mandate.drawdownComfort;
  const blueprintCadence =
    buildMode === 'curated'
      ? activeBasket.cadence
      : `±${mandate.estimatedDriftBandPct.toFixed(1)}% Drift · Sec 112A`;

  return (
    <Modal
      visible={onboardingOpen}
      animationType="slide"
      presentationStyle="fullScreen"
      onRequestClose={handleClose}
    >
      <SafeAreaView style={styles.safeArea}>
        {/* Top Bar: Back + 5-Step Progress + Close */}
        <View style={styles.topBar}>
          <View style={styles.topBarSide}>
            {screen > 1 ? (
              <Pressable onPress={handleBack} style={styles.topBtn}>
                <Text style={styles.topBtnText}>Back</Text>
              </Pressable>
            ) : (
              <View style={styles.topBtnPlaceholder} />
            )}
          </View>

          <View style={styles.progressTrack}>
            {[1, 2, 3, 4, 5].map((step) => {
              const filled = step <= screen;
              return (
                <View
                  key={step}
                  style={[styles.progressDot, filled && styles.progressDotActive]}
                />
              );
            })}
          </View>

          <View style={[styles.topBarSide, styles.topBarRight]}>
            <Pressable onPress={handleClose} style={styles.closeBtn} hitSlop={8}>
              <IconClose size={16} color={TOKENS.colors.textPrimary} />
            </Pressable>
          </View>
        </View>

        <ScrollView
          style={styles.scroll}
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
        >
          {/* SCREEN 1: Phone-First Entry + RIA Badge + 4-Step KYC Progress */}
          {screen === 1 && (
            <View style={styles.screenWrap}>
              <StatusPill label="RIA · Non-Custodial · Direct Demat" tone="emerald" />
              <Text style={styles.heroTitle}>
                Open your direct Demat wealth account in 3 minutes.
              </Text>
              <Text style={styles.heroSubtitle}>
                Whole-share equity, sovereign gold, and short-duration debt calibrated to your
                tax slab—without ever handing over custody of your funds.
              </Text>

              <SurfaceCard variant="elevated" padding={16} style={styles.faceIdCard}>
                <Text style={styles.stepEyebrow}>STEP 1 · MOBILE NUMBER</Text>
                <View style={styles.phoneRow}>
                  <View style={styles.phonePrefix}>
                    <Text style={[styles.phonePrefixText, TABULAR_NUMS]}>+91</Text>
                  </View>
                  <TextInput
                    value={kycState.phone}
                    onChangeText={(t) => updateKycState({ phone: t.replace(/\D/g, '').slice(0, 10) })}
                    keyboardType="number-pad"
                    maxLength={10}
                    placeholder="10-digit mobile number"
                    placeholderTextColor={TOKENS.colors.textTertiary}
                    style={[styles.phoneInput, TABULAR_NUMS]}
                  />
                </View>

                <View style={styles.kycBlock}>
                  <View style={styles.kycHeaderRow}>
                    <Text style={styles.kycTitle}>4-Step KYC Checklist</Text>
                    <Text style={styles.kycTime}>~2 min left</Text>
                  </View>
                  <View style={styles.kycStepsRow}>
                    {[
                      { key: 'panCompleted', label: '1. PAN' },
                      { key: 'ekycCompleted', label: '2. e-KYC' },
                      { key: 'bankCompleted', label: '3. Bank' },
                      { key: 'nomineeCompleted', label: '4. Nominee' },
                    ].map((item) => {
                      const done = Boolean(kycState[item.key as keyof typeof kycState]);
                      return (
                        <Pressable
                          key={item.key}
                          onPress={() => {
                            triggerSelectionHaptic();
                            updateKycState({ [item.key]: !done } as Record<string, boolean>);
                          }}
                          style={[styles.kycChip, done && styles.kycChipDone]}
                        >
                          <Text style={[styles.kycChipText, done && styles.kycChipTextDone]}>
                            {done ? `✓ ${item.label}` : item.label}
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              </SurfaceCard>

              <SurfaceCard variant="elevated" padding={18} style={styles.faceIdCard}>
                <View style={styles.faceIdRow}>
                  <View style={styles.faceIdIconWrap}>
                    <IconFaceId size={22} color={TOKENS.colors.textPrimary} />
                  </View>
                  <View style={styles.faceIdTextWrap}>
                    <Text style={TYPOGRAPHY.cardTitle}>Require Face ID on Launch</Text>
                    <Text style={styles.faceIdSub}>
                      Keep balances and CDSL holdings private on this device.
                    </Text>
                  </View>
                  <Switch
                    value={requireFaceId}
                    onValueChange={(val) => {
                      triggerSelectionHaptic();
                      setRequireFaceId(val);
                    }}
                    trackColor={{
                      false: TOKENS.colors.groupedFill,
                      true: TOKENS.colors.emerald,
                    }}
                    thumbColor={TOKENS.colors.card}
                  />
                </View>
              </SurfaceCard>

              <Pressable
                onPress={() => {
                  triggerSelectionHaptic();
                  setScreen(2);
                }}
                style={({ pressed }) => [styles.primaryBtn, pressed && styles.btnPressed]}
              >
                <Text style={styles.primaryBtnText}>Continue Setup (3 mins)</Text>
                <IconArrowRight size={16} color={TOKENS.colors.textInverse} />
              </Pressable>

              <Pressable
                onPress={() => {
                  triggerSelectionHaptic();
                  closeOnboarding();
                  openRiskProfile();
                }}
                style={styles.previewLinkBtn}
              >
                <Text style={styles.previewLinkText}>
                  See your Wealth Check &amp; Risk Fit first →
                </Text>
              </Pressable>
            </View>
          )}

          {/* SCREEN 2: Path Selector */}
          {screen === 2 && (
            <View style={styles.screenWrap}>
              <Text style={styles.stepEyebrow}>STEP 2 OF 5</Text>
              <Text style={styles.screenHeading}>How would you like to start?</Text>
              <Text style={styles.screenSub}>
                Select a battle-tested model basket or construct a 1-of-1 mandate around your
                ESOPs and tax bracket.
              </Text>

              <SurfaceCard variant="elevated" padding={18} style={styles.pathCard}>
                <View style={styles.pathHeaderRow}>
                  <Text style={TYPOGRAPHY.sectionTitle}>Pick from 3 Curated Baskets</Text>
                  <StatusPill label="Fastest" tone="neutral" />
                </View>
                <Text style={styles.pathDesc}>
                  Choose between Sikka SHIELD, CORE, or EDGE with pre-calibrated guardrails.
                </Text>

                <View style={styles.miniBasketRow}>
                  {CURATED_BASKETS.map((b) => {
                    const active = selectedBasketId === b.id;
                    return (
                      <Pressable
                        key={b.id}
                        onPress={() => {
                          triggerSelectionHaptic();
                          setSelectedBasketId(b.id);
                        }}
                        style={[styles.miniBasketChip, active && styles.miniBasketChipActive]}
                      >
                        <Text
                          style={[
                            styles.miniBasketTitle,
                            active && styles.miniBasketTitleActive,
                          ]}
                        >
                          {b.id}
                        </Text>
                        <Text
                          style={[
                            styles.miniBasketPct,
                            active && styles.miniBasketPctActive,
                          ]}
                        >
                          {b.targetProfilePct.toFixed(1)}%
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>

                <Pressable
                  onPress={handlePickCurated}
                  style={({ pressed }) => [styles.secondaryBtn, pressed && styles.btnPressed]}
                >
                  <Text style={styles.secondaryBtnText}>
                    Continue with {activeBasket.name}
                  </Text>
                  <IconArrowRight size={15} color={TOKENS.colors.textPrimary} />
                </Pressable>
              </SurfaceCard>

              <SurfaceCard variant="dark" padding={18} style={styles.pathCard}>
                <View style={styles.pathHeaderRow}>
                  <Text style={[TYPOGRAPHY.sectionTitle, { color: TOKENS.colors.textInverse }]}>
                    Build My 1-of-1 Personalized Portfolio
                  </Text>
                </View>
                <Text style={[styles.pathDesc, { color: TOKENS.colors.textInverseMuted }]}>
                  5 quick questions to calibrate your drawdown comfort, tax slab, and employer ESOP
                  lockouts.
                </Text>
                <Pressable
                  onPress={handlePickPersonalized}
                  style={({ pressed }) => [styles.chartreuseBtn, pressed && styles.btnPressed]}
                >
                  <Text style={styles.chartreuseBtnText}>Start 1-of-1 Wizard</Text>
                  <IconArrowRight size={15} color={TOKENS.colors.textPrimary} strokeWidth={2} />
                </Pressable>
              </SurfaceCard>
            </View>
          )}

          {/* SCREEN 3: 5-Question Personalization Wizard */}
          {screen === 3 && (
            <View style={styles.screenWrap}>
              <View style={styles.wizardMetaRow}>
                <Text style={styles.stepEyebrow}>QUESTION {wizardStep} OF 5</Text>
                <Text style={styles.wizardPct}>
                  {Math.round((wizardStep / 5) * 100)}%
                </Text>
              </View>

              <View style={styles.wizardBarTrack}>
                <View
                  style={[
                    styles.wizardBarFill,
                    { width: `${(wizardStep / 5) * 100}%` },
                  ]}
                />
              </View>

              {wizardStep === 1 && (
                <View style={styles.wizardBody}>
                  <Text style={styles.screenHeading}>What is your investment horizon?</Text>
                  <Text style={styles.screenSub}>
                    Longer horizons allow higher equity compounding while keeping drift controlled.
                  </Text>
                  <View style={styles.optionStack}>
                    {HORIZON_CHOICES.map((opt) => {
                      const selected = mandate.horizon === opt.value;
                      return (
                        <Pressable
                          key={opt.value}
                          onPress={() => {
                            triggerSelectionHaptic();
                            updateMandate({ horizon: opt.value });
                          }}
                          style={[styles.optionCard, selected && styles.optionCardActive]}
                        >
                          <View style={styles.optionTextWrap}>
                            <Text style={styles.optionTitle}>{opt.value}</Text>
                            <Text style={styles.optionSub}>{opt.subtitle}</Text>
                          </View>
                          {selected && <IconCheck size={18} color={TOKENS.colors.emerald} />}
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              )}

              {wizardStep === 2 && (
                <View style={styles.wizardBody}>
                  <Text style={styles.screenHeading}>Select your drawdown comfort</Text>
                  <Text style={styles.screenSub}>
                    Defines how much Sovereign Gold and Short Debt cushions your equity sleeve.
                  </Text>
                  <View style={styles.optionStack}>
                    {DRAWDOWN_CHOICES.map((opt) => {
                      const selected = mandate.drawdownComfort === opt.value;
                      return (
                        <Pressable
                          key={opt.value}
                          onPress={() => {
                            triggerSelectionHaptic();
                            updateMandate({ drawdownComfort: opt.value });
                          }}
                          style={[styles.optionCard, selected && styles.optionCardActive]}
                        >
                          <View style={styles.optionTextWrap}>
                            <Text style={styles.optionTitle}>{opt.value}</Text>
                            <Text style={styles.optionSub}>{opt.subtitle}</Text>
                          </View>
                          {selected && <IconCheck size={18} color={TOKENS.colors.emerald} />}
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              )}

              {wizardStep === 3 && (
                <View style={styles.wizardBody}>
                  <Text style={styles.screenHeading}>What is your target corpus?</Text>
                  <Text style={styles.screenSub}>
                    Used to size whole-share allocations without fractional cash drag.
                  </Text>
                  <SurfaceCard variant="elevated" padding={18}>
                    <View style={styles.corpusStepperRow}>
                      <Pressable
                        onPress={() => handleStepCorpus(-500_000)}
                        disabled={mandate.corpusINR <= MIN_CORPUS}
                        style={[
                          styles.stepperBtn,
                          mandate.corpusINR <= MIN_CORPUS && styles.stepperBtnDisabled,
                        ]}
                      >
                        <Text style={styles.stepperBtnText}>−</Text>
                      </Pressable>
                      <Text style={styles.corpusValueText}>{formatINR(mandate.corpusINR)}</Text>
                      <Pressable
                        onPress={() => handleStepCorpus(500_000)}
                        disabled={mandate.corpusINR >= MAX_CORPUS}
                        style={[
                          styles.stepperBtn,
                          mandate.corpusINR >= MAX_CORPUS && styles.stepperBtnDisabled,
                        ]}
                      >
                        <Text style={styles.stepperBtnText}>+</Text>
                      </Pressable>
                    </View>
                    <View style={styles.presetRow}>
                      {CORPUS_PRESETS.map((p) => {
                        const selected = mandate.corpusINR === p.value;
                        return (
                          <Pressable
                            key={p.label}
                            onPress={() => {
                              triggerSelectionHaptic();
                              updateMandate({ corpusINR: p.value });
                            }}
                            style={[styles.presetChip, selected && styles.presetChipActive]}
                          >
                            <Text
                              style={[
                                styles.presetChipText,
                                selected && styles.presetChipTextActive,
                              ]}
                            >
                              {p.label}
                            </Text>
                          </Pressable>
                        );
                      })}
                    </View>
                  </SurfaceCard>
                </View>
              )}

              {wizardStep === 4 && (
                <View style={styles.wizardBody}>
                  <Text style={styles.screenHeading}>Select your income tax slab</Text>
                  <Text style={styles.screenSub}>
                    Helps avoid short-term capital gains and schedule Sec 112A tax-free resets.
                  </Text>
                  <View style={styles.optionStack}>
                    {TAX_SLAB_CHOICES.map((opt) => {
                      const selected = mandate.taxSlab === opt.value;
                      return (
                        <Pressable
                          key={opt.value}
                          onPress={() => {
                            triggerSelectionHaptic();
                            updateMandate({ taxSlab: opt.value });
                          }}
                          style={[styles.optionCard, selected && styles.optionCardActive]}
                        >
                          <View style={styles.optionTextWrap}>
                            <Text style={styles.optionTitle}>{opt.value}</Text>
                            <Text style={styles.optionSub}>{opt.subtitle}</Text>
                          </View>
                          {selected && <IconCheck size={18} color={TOKENS.colors.emerald} />}
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              )}

              {wizardStep === 5 && (
                <View style={styles.wizardBody}>
                  <Text style={styles.screenHeading}>Any employer ESOP lockouts?</Text>
                  <Text style={styles.screenSub}>
                    Locked out of buys to avoid concentration risk in your total net worth.
                  </Text>
                  <SurfaceCard variant="elevated" padding={18}>
                    <View style={styles.esopGrid}>
                      {ESOP_OPTIONS.map((ticker) => {
                        const locked = mandate.excludedTickers.includes(ticker);
                        return (
                          <Pressable
                            key={ticker}
                            onPress={() => toggleEsopTicker(ticker)}
                            style={[styles.esopChip, locked && styles.esopChipActive]}
                          >
                            {locked ? (
                              <IconCheck size={13} color={TOKENS.colors.textInverse} />
                            ) : (
                              <IconPlus size={13} color={TOKENS.colors.textSecondary} />
                            )}
                            <Text
                              style={[
                                styles.esopChipText,
                                locked && styles.esopChipTextActive,
                              ]}
                            >
                              {ticker}
                            </Text>
                          </Pressable>
                        );
                      })}
                    </View>
                  </SurfaceCard>
                </View>
              )}

              <Pressable
                onPress={handleWizardNext}
                style={({ pressed }) => [styles.primaryBtn, pressed && styles.btnPressed]}
              >
                <Text style={styles.primaryBtnText}>
                  {wizardStep < 5 ? 'Continue' : 'Generate Custom Blueprint'}
                </Text>
                <IconArrowRight size={16} color={TOKENS.colors.textInverse} />
              </Pressable>
            </View>
          )}

          {/* SCREEN 4: Generated Custom Blueprint */}
          {screen === 4 && (
            <View style={styles.screenWrap}>
              <Text style={styles.stepEyebrow}>STEP 4 OF 5</Text>
              <Text style={styles.screenHeading}>Your Custom Blueprint</Text>
              <Text style={styles.screenSub}>
                Calibrated for {activeStrategy} across whole-share Demat execution.
              </Text>

              <SurfaceCard variant="dark" padding={20} style={styles.blueprintCard}>
                <View style={styles.blueprintTopRow}>
                  <Text style={styles.blueprintEyebrow}>TARGET SLEEVE WEIGHTS</Text>
                  <StatusPill label={blueprintRiskProfile} tone="emerald" />
                </View>

                <View style={styles.blueprintMetricsRow}>
                  <View style={styles.blueprintMetric}>
                    <Text style={styles.blueprintMetricVal}>{blueprintEquity}%</Text>
                    <Text style={styles.blueprintMetricLbl}>Equity</Text>
                  </View>
                  <View style={styles.blueprintDivider} />
                  <View style={styles.blueprintMetric}>
                    <Text style={styles.blueprintMetricVal}>{blueprintGold}%</Text>
                    <Text style={styles.blueprintMetricLbl}>Gold</Text>
                  </View>
                  <View style={styles.blueprintDivider} />
                  <View style={styles.blueprintMetric}>
                    <Text style={styles.blueprintMetricVal}>{blueprintDebt}%</Text>
                    <Text style={styles.blueprintMetricLbl}>Debt</Text>
                  </View>
                </View>

                <View style={styles.blueprintDetails}>
                  <View style={styles.blueprintDetailRow}>
                    <Text style={styles.blueprintDetailKey}>Rebalance Cadence</Text>
                    <Text style={styles.blueprintDetailVal}>{blueprintCadence}</Text>
                  </View>
                  <View style={styles.blueprintDetailRow}>
                    <Text style={styles.blueprintDetailKey}>Portfolio Breadth</Text>
                    <Text style={styles.blueprintDetailVal}>{mandate.stockCount} stocks</Text>
                  </View>
                  <View style={styles.blueprintDetailRow}>
                    <Text style={styles.blueprintDetailKey}>Tax Optimization</Text>
                    <Text style={styles.blueprintDetailVal}>Sec 112A ₹1.25L Reset</Text>
                  </View>
                </View>
              </SurfaceCard>

              <Pressable
                onPress={() => {
                  triggerSelectionHaptic();
                  setScreen(5);
                }}
                style={({ pressed }) => [styles.primaryBtn, pressed && styles.btnPressed]}
              >
                <Text style={styles.primaryBtnText}>Connect Your Broker</Text>
                <IconArrowRight size={16} color={TOKENS.colors.textInverse} />
              </Pressable>
            </View>
          )}

          {/* SCREEN 5: Two Demat Routes + e-Sign Preview + Connect Broker */}
          {screen === 5 && (
            <View style={styles.screenWrap}>
              <Text style={styles.stepEyebrow}>STEP 5 OF 5</Text>
              <Text style={styles.screenHeading}>Choose your Demat route</Text>
              <Text style={styles.screenSub}>
                Say plainly what we can and cannot do on each route.
              </Text>

              <View style={styles.optionStack}>
                {[
                  {
                    id: 'sikka_direct' as const,
                    title: 'Sikka Direct Demat Route',
                    sub: 'Can: 1-tap rebalance & SIP execution via broker 2FA. Cannot: Move cash without your approval.',
                  },
                  {
                    id: 'readonly_cdsl_nsdl' as const,
                    title: 'Link Existing CDSL / NSDL (Read-Only)',
                    sub: 'Can: Track net worth, drift & Sec 112A tax lots. Cannot: Place buy/sell orders automatically.',
                  },
                ].map((route) => {
                  const selected = kycState.dematRoute === route.id;
                  return (
                    <Pressable
                      key={route.id}
                      onPress={() => {
                        triggerSelectionHaptic();
                        updateKycState({ dematRoute: route.id });
                      }}
                      style={[styles.optionCard, selected && styles.optionCardActive]}
                    >
                      <View style={styles.optionTextWrap}>
                        <Text style={styles.optionTitle}>{route.title}</Text>
                        <Text style={styles.optionSub}>{route.sub}</Text>
                      </View>
                      {selected && <IconCheck size={18} color={TOKENS.colors.emerald} />}
                    </Pressable>
                  );
                })}
              </View>

              <SurfaceCard variant="grouped" padding={14} style={styles.guaranteeCard}>
                <Text style={styles.kycTitle}>e-Sign &amp; Disclosures (Preview)</Text>
                <View style={styles.kycStepsRow}>
                  {[
                    { key: 'advisorySigned', label: 'Advisory Agreement' },
                    { key: 'riskDisclosureSigned', label: 'Risk Disclosure' },
                  ].map((item) => {
                    const signed = Boolean(kycState[item.key as keyof typeof kycState]);
                    return (
                      <Pressable
                        key={item.key}
                        onPress={() => {
                          triggerSelectionHaptic();
                          updateKycState({ [item.key]: !signed } as Record<string, boolean>);
                        }}
                        style={[styles.kycChip, signed && styles.kycChipDone]}
                      >
                        <Text style={[styles.kycChipText, signed && styles.kycChipTextDone]}>
                          {signed ? `✓ ${item.label}` : `Sign ${item.label}`}
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>
                <Text style={styles.guaranteeBody}>
                  Note: Autopay bank mandate activation is skipped until bank settlement onboarding is live.
                </Text>
              </SurfaceCard>

              <View style={styles.optionStack}>
                {BROKERS.map((broker) => {
                  const selected = chosenBroker === broker.id;
                  return (
                    <Pressable
                      key={broker.id}
                      onPress={() => {
                        triggerSelectionHaptic();
                        setChosenBroker(broker.id);
                      }}
                      style={[styles.optionCard, selected && styles.optionCardActive]}
                    >
                      <View style={styles.optionTextWrap}>
                        <Text style={styles.optionTitle}>{broker.id}</Text>
                        <Text style={styles.optionSub}>
                          {broker.subtitle} · {broker.depository}
                        </Text>
                      </View>
                      {selected && <IconCheck size={18} color={TOKENS.colors.emerald} />}
                    </Pressable>
                  );
                })}
              </View>

              <Pressable
                onPress={handleCompleteOnboarding}
                style={({ pressed }) => [styles.primaryBtn, pressed && styles.btnPressed]}
              >
                <Text style={styles.primaryBtnText}>Connect {chosenBroker} &amp; Finish</Text>
                <IconCheck size={16} color={TOKENS.colors.textInverse} />
              </Pressable>
            </View>
          )}
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: TOKENS.spacing.screen,
    paddingVertical: 12,
  },
  topBarSide: {
    width: 60,
    alignItems: 'flex-start',
  },
  topBarRight: {
    alignItems: 'flex-end',
  },
  topBtn: {
    paddingVertical: 6,
    paddingRight: 8,
  },
  topBtnPlaceholder: {
    width: 40,
    height: 28,
  },
  topBtnText: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  progressTrack: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  progressDot: {
    width: 22,
    height: 4,
    borderRadius: 2,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  progressDotActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  closeBtn: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 12,
    paddingBottom: 48,
  },
  screenWrap: {
    gap: 16,
  },
  heroTitle: {
    ...TYPOGRAPHY.screenTitle,
    fontSize: 28,
    lineHeight: 34,
    letterSpacing: -0.8,
  },
  heroSubtitle: {
    ...TYPOGRAPHY.body,
    fontSize: 15,
    lineHeight: 22,
    color: TOKENS.colors.textSecondary,
  },
  faceIdCard: {
    marginTop: 4,
  },
  faceIdRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  faceIdIconWrap: {
    width: 42,
    height: 42,
    borderRadius: 12,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  faceIdTextWrap: {
    flex: 1,
  },
  faceIdSub: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textSecondary,
    marginTop: 2,
  },
  trustCard: {
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
  },
  trustRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  trustText: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textSecondary,
    flex: 1,
    lineHeight: 18,
  },
  phoneRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginTop: 8,
  },
  phonePrefix: {
    height: 44,
    paddingHorizontal: 12,
    borderRadius: 10,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  phonePrefixText: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  phoneInput: {
    flex: 1,
    height: 44,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    paddingHorizontal: 12,
    fontSize: 15,
    color: TOKENS.colors.textPrimary,
    backgroundColor: TOKENS.colors.canvas,
  },
  kycBlock: {
    marginTop: 14,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: TOKENS.colors.divider,
  },
  kycHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  kycTitle: {
    fontSize: 12,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  kycTime: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  kycStepsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginTop: 4,
  },
  kycChip: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 8,
    backgroundColor: TOKENS.colors.groupedFill,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
  },
  kycChipDone: {
    backgroundColor: TOKENS.colors.emeraldSoft,
    borderColor: TOKENS.colors.emerald,
  },
  kycChipText: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  kycChipTextDone: {
    color: TOKENS.colors.emerald,
  },
  previewLinkBtn: {
    minHeight: 42,
    alignItems: 'center',
    justifyContent: 'center',
  },
  previewLinkText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.emerald,
  },
  stepEyebrow: {
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.9,
    color: TOKENS.colors.textTertiary,
  },
  screenHeading: {
    ...TYPOGRAPHY.screenTitle,
    fontSize: 24,
    lineHeight: 30,
  },
  screenSub: {
    ...TYPOGRAPHY.body,
    color: TOKENS.colors.textSecondary,
    marginTop: -6,
  },
  pathCard: {
    gap: 12,
  },
  pathHeaderRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  pathDesc: {
    ...TYPOGRAPHY.body,
    fontSize: 13,
    lineHeight: 19,
    color: TOKENS.colors.textSecondary,
  },
  miniBasketRow: {
    flexDirection: 'row',
    gap: 8,
  },
  miniBasketChip: {
    flex: 1,
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.md,
    paddingVertical: 10,
    paddingHorizontal: 8,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: 'transparent',
  },
  miniBasketChipActive: {
    backgroundColor: TOKENS.colors.card,
    borderColor: TOKENS.colors.darkCard,
  },
  miniBasketTitle: {
    fontSize: 12,
    fontWeight: '700',
    color: TOKENS.colors.textSecondary,
  },
  miniBasketTitleActive: {
    color: TOKENS.colors.textPrimary,
  },
  miniBasketPct: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textTertiary,
    marginTop: 2,
    ...TABULAR_NUMS,
  },
  miniBasketPctActive: {
    color: TOKENS.colors.emerald,
  },
  primaryBtn: {
    marginTop: 8,
    backgroundColor: TOKENS.colors.darkCard,
    borderRadius: TOKENS.radius.md,
    paddingVertical: 15,
    paddingHorizontal: 18,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  primaryBtnText: {
    fontSize: 15,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  secondaryBtn: {
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.md,
    paddingVertical: 13,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  secondaryBtnText: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  chartreuseBtn: {
    backgroundColor: TOKENS.colors.chartreuse,
    borderRadius: TOKENS.radius.md,
    paddingVertical: 14,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  chartreuseBtnText: {
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  btnPressed: {
    transform: [{ scale: 0.98 }],
    opacity: 0.9,
  },

  // Wizard
  wizardMetaRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  wizardPct: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  wizardBarTrack: {
    height: 6,
    borderRadius: 3,
    backgroundColor: TOKENS.colors.groupedFill,
    overflow: 'hidden',
  },
  wizardBarFill: {
    height: '100%',
    backgroundColor: TOKENS.colors.emerald,
    borderRadius: 3,
  },
  wizardBody: {
    gap: 14,
    marginTop: 4,
  },
  optionStack: {
    gap: 10,
  },
  optionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.card,
    borderRadius: TOKENS.radius.lg,
    padding: 16,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    ...CARD_SHADOW,
  },
  optionCardActive: {
    borderColor: TOKENS.colors.emerald,
    backgroundColor: '#F3FBF7',
  },
  optionTextWrap: {
    flex: 1,
    paddingRight: 12,
  },
  optionTitle: {
    ...TYPOGRAPHY.cardTitle,
    ...TABULAR_NUMS,
  },
  optionSub: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textSecondary,
    marginTop: 3,
    ...TABULAR_NUMS,
  },
  corpusStepperRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.lg,
    padding: 8,
    marginBottom: 14,
  },
  stepperBtn: {
    width: 40,
    height: 40,
    borderRadius: TOKENS.radius.md,
    backgroundColor: TOKENS.colors.card,
    alignItems: 'center',
    justifyContent: 'center',
    ...CARD_SHADOW,
  },
  stepperBtnDisabled: {
    opacity: 0.4,
  },
  stepperBtnText: {
    fontSize: 20,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  corpusValueText: {
    fontSize: 22,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  presetRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  presetChip: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  presetChipActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  presetChipText: {
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  presetChipTextActive: {
    color: TOKENS.colors.textInverse,
    fontWeight: '600',
  },
  esopGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
  },
  esopChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  esopChipActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  esopChipText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  esopChipTextActive: {
    color: TOKENS.colors.textInverse,
  },

  // Blueprint
  blueprintCard: {
    gap: 16,
  },
  blueprintTopRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  blueprintEyebrow: {
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.9,
    color: TOKENS.colors.chartreuse,
  },
  blueprintMetricsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: 'rgba(255, 255, 255, 0.06)',
    borderRadius: TOKENS.radius.md,
    paddingVertical: 16,
    paddingHorizontal: 12,
  },
  blueprintMetric: {
    flex: 1,
    alignItems: 'center',
  },
  blueprintMetricVal: {
    fontSize: 22,
    fontWeight: '700',
    color: TOKENS.colors.textInverse,
    ...TABULAR_NUMS,
  },
  blueprintMetricLbl: {
    fontSize: 11,
    color: TOKENS.colors.textInverseMuted,
    marginTop: 3,
  },
  blueprintDivider: {
    width: 1,
    height: 28,
    backgroundColor: 'rgba(255, 255, 255, 0.12)',
  },
  blueprintDetails: {
    gap: 10,
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.1)',
    paddingTop: 14,
  },
  blueprintDetailRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  blueprintDetailKey: {
    fontSize: 13,
    color: TOKENS.colors.textInverseMuted,
  },
  blueprintDetailVal: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
    ...TABULAR_NUMS,
  },

  // Guarantee
  guaranteeCard: {
    borderWidth: 1,
    borderColor: 'rgba(13, 148, 104, 0.25)',
    backgroundColor: TOKENS.colors.emeraldSoft,
  },
  guaranteeRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 12,
  },
  guaranteeIcon: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.card,
    alignItems: 'center',
    justifyContent: 'center',
  },
  guaranteeTextWrap: {
    flex: 1,
  },
  guaranteeTitle: {
    ...TYPOGRAPHY.cardTitle,
    color: TOKENS.colors.textPrimary,
  },
  guaranteeBody: {
    ...TYPOGRAPHY.sublabel,
    color: TOKENS.colors.textSecondary,
    marginTop: 3,
    lineHeight: 18,
  },
});
