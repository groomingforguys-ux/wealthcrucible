import React, { useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { useMfd } from '../context/MfdContext';
import { formatInr, formatPct } from '../lib/format';
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from '../lib/mfdConfig';
import { STAGGER_MS } from '../lib/motion';
import { fonts, palette, radius } from '../theme/tokens';
import type { SipDay } from '../types';
import {
  CheckCircleIcon,
  ChevronRightIcon,
  LockIcon,
  ShieldIcon,
  UploadIcon,
} from '../components/Icons';
import { AppButton, Card } from '../components/Primitives';
import { AnimatedNumber, FadeInView } from '../components/Motion';
import { SikkaLogo } from '../components/SikkaLogo';

type ActivationMode = 'SIP' | 'Lumpsum' | 'Both';
const SIP_DAYS: SipDay[] = [5, 10, 15, 25];

export const HomeScreen: React.FC = () => {
  const {
    portfolio,
    pendingOrder,
    riskProfile,
    suitabilityDraft,
    assignedBasket,
    setCasModalOpen,
    setRiskModalOpen,
    setActiveTab,
    openRequestSheet,
    session,
  } = useMfd();

  const [mode, setMode] = useState<ActivationMode>(
    suitabilityDraft.investmentMode || 'SIP'
  );
  const [sipText, setSipText] = useState(
    String(riskProfile.sipInr || suitabilityDraft.sipInr || 25000)
  );
  const [lumpText, setLumpText] = useState(
    String(riskProfile.lumpsumInr || suitabilityDraft.lumpsumInr || 100000)
  );
  const [sipDay, setSipDay] = useState<SipDay>(10);

  const parsedSip = Number(sipText.replace(/[^0-9]/g, '')) || 0;
  const parsedLump = Number(lumpText.replace(/[^0-9]/g, '')) || 0;

  const previewBase =
    mode === 'SIP' ? parsedSip : mode === 'Lumpsum' ? parsedLump : parsedSip + parsedLump;

  const equityTarget = assignedBasket.allocation
    .filter((a) => a.assetClass === 'Equity')
    .reduce((sum, a) => sum + a.pct, 0);
  const currentEquity = portfolio?.assetClassPct.Equity ?? 0;
  const driftDelta = currentEquity - equityTarget;

  const handleStartInvesting = () => {
    const summaryParts: string[] = [];
    if (mode === 'SIP' || mode === 'Both') {
      summaryParts.push(`SIP ${formatInr(parsedSip)}/mo (${sipDay}th)`);
    }
    if (mode === 'Lumpsum' || mode === 'Both') {
      summaryParts.push(`Lumpsum ${formatInr(parsedLump)}`);
    }
    openRequestSheet(assignedBasket, {
      intent: mode,
      sipAmountInr: mode === 'Lumpsum' ? undefined : parsedSip,
      lumpsumAmountInr: mode === 'SIP' ? undefined : parsedLump,
      sipDayOfMonth: mode === 'Lumpsum' ? undefined : sipDay,
      amountInr: mode === 'Lumpsum' ? parsedLump : parsedSip,
      note: `${assignedBasket.name} Basket · ${summaryParts.join(' + ')}`,
    });
  };

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <FadeInView delay={0}>
        <View style={styles.topRow}>
          <View style={styles.brandBlock}>
            <SikkaLogo />
            <Text selectable style={styles.brandSub}>
              {MFD_ROLE_LABEL}
              {MFD_ARN ? ` · ${MFD_ARN}` : ''}
            </Text>
          </View>
        </View>
      </FadeInView>

      {!portfolio ? (
        /* STATE A: Pre-Investment Basket Activation Flow */
        <>
          <FadeInView delay={STAGGER_MS}>
            <Card dark style={styles.heroCard}>
              <View style={styles.heroTop}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.heroLabel}>Activate your basket</Text>
                  <Text style={styles.basketName}>{assignedBasket.name} Basket</Text>
                  <Text style={styles.heroMeta}>
                    {assignedBasket.horizon} · Score {riskProfile.score}/100 · ₹0 fee
                  </Text>
                </View>
                <Pressable
                  onPress={() => setRiskModalOpen(true)}
                  style={styles.retakePill}
                >
                  <Text style={styles.retakeText}>Edit fit</Text>
                </Pressable>
              </View>

              <View style={styles.allocTrack}>
                {assignedBasket.allocation.map((a, idx) => (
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

              {/* Built-in Mode Switcher */}
              <View style={styles.modeTrack}>
                {(
                  [
                    { id: 'SIP', label: 'Monthly SIP' },
                    { id: 'Lumpsum', label: 'Lumpsum' },
                    { id: 'Both', label: 'Both' },
                  ] as const
                ).map((item) => {
                  const active = mode === item.id;
                  return (
                    <Pressable
                      key={item.id}
                      onPress={() => {
                        Haptics.selectionAsync().catch(() => {});
                        setMode(item.id);
                      }}
                      style={[styles.modeBtn, active && styles.modeBtnActive]}
                    >
                      <Text
                        style={[
                          styles.modeBtnText,
                          active && styles.modeBtnTextActive,
                        ]}
                      >
                        {item.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>

              {/* Amount Inputs */}
              <View style={styles.inputRow}>
                {mode === 'SIP' || mode === 'Both' ? (
                  <View style={styles.inputCol}>
                    <Text style={styles.inputLabel}>Monthly SIP (₹)</Text>
                    <TextInput
                      value={sipText}
                      onChangeText={setSipText}
                      keyboardType="numeric"
                      placeholder="25000"
                      placeholderTextColor="#7D8C7D"
                      style={styles.darkInput}
                    />
                  </View>
                ) : null}
                {mode === 'Lumpsum' || mode === 'Both' ? (
                  <View style={styles.inputCol}>
                    <Text style={styles.inputLabel}>Lumpsum (₹)</Text>
                    <TextInput
                      value={lumpText}
                      onChangeText={setLumpText}
                      keyboardType="numeric"
                      placeholder="100000"
                      placeholderTextColor="#7D8C7D"
                      style={styles.darkInput}
                    />
                  </View>
                ) : null}
              </View>

              {/* SIP Debit Date Pills */}
              {mode === 'SIP' || mode === 'Both' ? (
                <View style={styles.dayWrap}>
                  <Text style={styles.inputLabel}>SIP debit date</Text>
                  <View style={styles.dayRow}>
                    {SIP_DAYS.map((d) => {
                      const active = sipDay === d;
                      return (
                        <Pressable
                          key={d}
                          onPress={() => {
                            Haptics.selectionAsync().catch(() => {});
                            setSipDay(d);
                          }}
                          style={[styles.dayPill, active && styles.dayPillActive]}
                        >
                          <Text
                            style={[
                              styles.dayPillText,
                              active && styles.dayPillTextActive,
                            ]}
                          >
                            {d}th
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                </View>
              ) : null}

              {/* Live Rupee Split Preview (Scheme Names Blurred) */}
              <View style={styles.previewBox}>
                <View style={styles.previewHead}>
                  <Text style={styles.previewHeadText}>Category split preview</Text>
                  <Text style={styles.previewHeadTotal}>
                    {formatInr(previewBase)}
                  </Text>
                </View>
                {assignedBasket.allocation.map((a) => {
                  const rupees = Math.round((previewBase * a.pct) / 100);
                  return (
                    <View key={a.label} style={styles.previewRow}>
                      <View style={{ flex: 1, gap: 3 }}>
                        <Text style={styles.previewCat}>{a.label}</Text>
                        <View style={styles.lockRow}>
                          <LockIcon size={10} color="#9AA69A" />
                          <View style={styles.blurStrip} />
                        </View>
                      </View>
                      <Text style={styles.previewAmt}>
                        {formatInr(rupees)}
                      </Text>
                    </View>
                  );
                })}
                <Text style={styles.unlockHint}>
                  Exact Regular Growth schemes unlock after KYC &amp; activation.
                </Text>
              </View>

              <AppButton
                label="Start Investing in This Basket"
                variant="acid"
                onPress={handleStartInvesting}
              />
            </Card>
          </FadeInView>

          {/* Activation Status Card when Pending Order exists */}
          {pendingOrder ? (
            <FadeInView delay={STAGGER_MS * 1.5}>
              <Card style={styles.statusCard}>
                <View style={styles.statusHead}>
                  <Text style={styles.statusTitle}>
                    Plan submitted · Ref #{pendingOrder.leadId}
                  </Text>
                  <Text style={styles.statusMeta}>
                    {pendingOrder.submittedAt}
                  </Text>
                </View>
                <View style={styles.statusSteps}>
                  <View style={styles.statusStepRow}>
                    <CheckCircleIcon size={16} color={palette.success} />
                    <Text style={styles.statusStepDone}>
                      {pendingOrder.basketName} plan received
                    </Text>
                  </View>
                  <View style={styles.statusStepRow}>
                    <View style={styles.stepDotActive} />
                    <Text style={styles.statusStepText}>
                      KYC &amp; BSE/MFU mandate link sent to your email/WhatsApp
                    </Text>
                  </View>
                  <View style={styles.statusStepRow}>
                    <View style={styles.stepDotIdle} />
                    <Text style={styles.statusStepMuted}>
                      Units allotted in your PAN folios
                    </Text>
                  </View>
                </View>
              </Card>
            </FadeInView>
          ) : null}

          {/* 3-Step How Execution Works */}
          <FadeInView delay={STAGGER_MS * 2}>
            <Card style={styles.stepsCard}>
              <Text style={styles.cardHeading}>How execution works</Text>
              {[
                { n: '1', text: 'Choose SIP / Lumpsum' },
                { n: '2', text: 'Approve official BSE / MFU payment & UPI Autopay link' },
                { n: '3', text: 'Track & drift-check in Sikka' },
              ].map((step) => (
                <View key={step.n} style={styles.execRow}>
                  <View style={styles.execNum}>
                    <Text style={styles.execNumText}>{step.n}</Text>
                  </View>
                  <Text style={styles.execText}>{step.text}</Text>
                </View>
              ))}
            </Card>
          </FadeInView>

          {/* Quiet Secondary CAS Prompt */}
          <FadeInView delay={STAGGER_MS * 2.5}>
            <Pressable
              onPress={() => setCasModalOpen(true)}
              style={({ pressed }) => [
                styles.casRow,
                pressed && { opacity: 0.82 },
              ]}
            >
              <View style={styles.casIconWrap}>
                <UploadIcon size={16} color={palette.ink} />
              </View>
              <View style={{ flex: 1 }}>
                <Text style={styles.casTitle}>
                  Already have mutual funds? Upload CAS PDF
                </Text>
                <Text style={styles.casSub}>Unlock Portfolio X-Ray &amp; drift check</Text>
              </View>
              <ChevronRightIcon size={15} />
            </Pressable>
          </FadeInView>
        </>
      ) : (
        /* STATE B: Invested / Portfolio Active Dashboard */
        <>
          <FadeInView delay={STAGGER_MS}>
            <Card dark style={styles.heroCard}>
              <View style={styles.heroTop}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.heroLabel}>Your basket</Text>
                  <Text style={styles.basketName}>{assignedBasket.name} Basket</Text>
                  <Text style={styles.heroMeta}>
                    {assignedBasket.horizon} · {riskProfile.score}/100 · ₹0 fee
                  </Text>
                </View>
              </View>

              <View style={styles.allocTrack}>
                {assignedBasket.allocation.map((a, idx) => (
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

              <View style={styles.dividerDark} />

              <View style={styles.corpusRow}>
                <View>
                  <Text style={styles.heroLabel}>Portfolio value</Text>
                  <AnimatedNumber
                    value={portfolio.totalValueInr}
                    formatter={(v) => formatInr(v)}
                    style={styles.heroValue}
                    delay={0.08}
                  />
                  <Text style={styles.heroMeta}>
                    {portfolio.schemeCount} schemes · {portfolio.asOfLabel}
                  </Text>
                </View>
              </View>

              <View style={styles.heroActions}>
                <AppButton
                  label="Invest More"
                  variant="acid"
                  onPress={() => openRequestSheet(assignedBasket, { intent: 'SIP' })}
                  style={{ flex: 1 }}
                />
                <AppButton
                  label="Upload CAS PDF"
                  variant="outline"
                  icon={<UploadIcon size={15} color={palette.ink} />}
                  onPress={() => setCasModalOpen(true)}
                  style={{ flex: 1 }}
                />
              </View>
            </Card>
          </FadeInView>

          {Math.abs(driftDelta) >= 4 ? (
            <FadeInView delay={STAGGER_MS * 1.5}>
              <Pressable
                onPress={() => setActiveTab('portfolio')}
                style={({ pressed }) => [
                  styles.driftRow,
                  pressed && { opacity: 0.85 },
                ]}
              >
                <View style={styles.driftDot} />
                <Text style={styles.driftRowText}>
                  Drift detected — review next month&apos;s SIP split
                </Text>
                <ChevronRightIcon size={15} />
              </Pressable>
            </FadeInView>
          ) : null}

          <FadeInView delay={STAGGER_MS * 2}>
            <View style={styles.statGrid}>
              <Card style={styles.statCard}>
                <Text style={styles.statLabel}>Equity</Text>
                <AnimatedNumber
                  value={currentEquity}
                  formatter={(v) => formatPct(v, 0)}
                  style={styles.statValue}
                  delay={0.14}
                />
                <Text style={styles.statNote}>
                  Target {equityTarget}% ({driftDelta >= 0 ? '+' : ''}
                  {driftDelta}%)
                </Text>
              </Card>
              <Card style={styles.statCard}>
                <Text style={styles.statLabel}>Alerts</Text>
                <AnimatedNumber
                  value={
                    portfolio.concentrationAlerts.length +
                    portfolio.duplicateFolioAlerts.length
                  }
                  formatter={(v) => `${Math.round(v)}`}
                  style={styles.statValue}
                  delay={0.18}
                />
                <Text style={styles.statNote}>To review</Text>
              </Card>
            </View>
          </FadeInView>
        </>
      )}

      <FadeInView delay={STAGGER_MS * 3}>
        <Pressable
          onPress={() => setActiveTab('account')}
          style={({ pressed }) => [styles.linkRow, pressed && { opacity: 0.8 }]}
        >
          <View style={styles.shieldWrap}>
            <ShieldIcon size={17} color={palette.ink} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={styles.linkTitle}>
              {session ? session.email : 'Sign in to your account'}
            </Text>
            <Text selectable style={styles.linkSub}>
              {MFD_NAME}
              {MFD_ARN ? ` · ${MFD_ARN}` : ` · ${MFD_ROLE_LABEL}`}
            </Text>
          </View>
          <ChevronRightIcon />
        </Pressable>
      </FadeInView>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: palette.bg,
  },
  content: {
    padding: 18,
    paddingBottom: 28,
    gap: 14,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    marginBottom: 2,
  },
  brandBlock: {
    gap: 3,
  },
  brandSub: {
    fontFamily: fonts.sans,
    fontSize: 11,
    color: palette.inkMuted,
  },
  heroCard: {
    padding: 18,
    gap: 12,
  },
  heroTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: 10,
  },
  heroLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: '#A9B5A8',
  },
  basketName: {
    fontFamily: fonts.displayBold,
    fontSize: 24,
    letterSpacing: -0.6,
    color: palette.surface,
    marginTop: 2,
  },
  heroMeta: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#C7CFC6',
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  retakePill: {
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.2)',
    paddingHorizontal: 10,
    paddingVertical: 5,
  },
  retakeText: {
    fontFamily: fonts.sansMedium,
    fontSize: 11,
    color: '#DCE2DA',
  },
  allocTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 99,
    overflow: 'hidden',
    gap: 2,
  },
  modeTrack: {
    flexDirection: 'row',
    backgroundColor: 'rgba(255,255,255,0.08)',
    borderRadius: radius.sm,
    padding: 3,
    gap: 3,
  },
  modeBtn: {
    flex: 1,
    paddingVertical: 8,
    borderRadius: radius.xs,
    alignItems: 'center',
  },
  modeBtnActive: {
    backgroundColor: palette.acid,
  },
  modeBtnText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: '#C7CFC6',
  },
  modeBtnTextActive: {
    color: palette.ink,
  },
  inputRow: {
    flexDirection: 'row',
    gap: 10,
  },
  inputCol: {
    flex: 1,
    gap: 5,
  },
  inputLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: '#B8C2B7',
  },
  darkInput: {
    backgroundColor: 'rgba(255,255,255,0.08)',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.16)',
    borderRadius: radius.sm,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontFamily: fonts.sansBold,
    fontSize: 15,
    color: palette.surface,
    fontVariant: ['tabular-nums'],
  },
  dayWrap: {
    gap: 6,
  },
  dayRow: {
    flexDirection: 'row',
    gap: 8,
  },
  dayPill: {
    flex: 1,
    paddingVertical: 7,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.18)',
    alignItems: 'center',
  },
  dayPillActive: {
    backgroundColor: 'rgba(223, 242, 100, 0.16)',
    borderColor: palette.acid,
  },
  dayPillText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: '#C7CFC6',
    fontVariant: ['tabular-nums'],
  },
  dayPillTextActive: {
    color: palette.acid,
  },
  previewBox: {
    backgroundColor: 'rgba(255,255,255,0.05)',
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.1)',
    padding: 12,
    gap: 8,
  },
  previewHead: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(255,255,255,0.09)',
    paddingBottom: 6,
  },
  previewHeadText: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: '#B8C2B7',
  },
  previewHeadTotal: {
    fontFamily: fonts.sansBold,
    fontSize: 12.5,
    color: palette.acid,
    fontVariant: ['tabular-nums'],
  },
  previewRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
  },
  previewCat: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: '#E5EAE3',
  },
  lockRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  blurStrip: {
    height: 6,
    width: 84,
    borderRadius: 3,
    backgroundColor: 'rgba(255,255,255,0.14)',
  },
  previewAmt: {
    fontFamily: fonts.sansBold,
    fontSize: 13,
    color: palette.surface,
    fontVariant: ['tabular-nums'],
  },
  unlockHint: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    color: '#9BA69A',
    marginTop: 2,
  },
  statusCard: {
    gap: 10,
    backgroundColor: palette.successSoft,
    borderColor: '#C2DEC9',
  },
  statusHead: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  statusTitle: {
    fontFamily: fonts.displayBold,
    fontSize: 15,
    color: palette.ink,
    flex: 1,
  },
  statusMeta: {
    fontFamily: fonts.sans,
    fontSize: 11,
    color: palette.inkSecondary,
  },
  statusSteps: {
    gap: 8,
  },
  statusStepRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  statusStepDone: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12.5,
    color: palette.success,
    flex: 1,
  },
  statusStepText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.ink,
    flex: 1,
  },
  statusStepMuted: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    color: palette.inkMuted,
    flex: 1,
  },
  stepDotActive: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: palette.bronze,
    marginHorizontal: 3,
  },
  stepDotIdle: {
    width: 10,
    height: 10,
    borderRadius: 5,
    borderWidth: 1.5,
    borderColor: palette.borderStrong,
    marginHorizontal: 3,
  },
  stepsCard: {
    gap: 10,
  },
  cardHeading: {
    fontFamily: fonts.displayBold,
    fontSize: 16,
    letterSpacing: -0.4,
    color: palette.ink,
  },
  execRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  execNum: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: palette.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  execNumText: {
    fontFamily: fonts.sansBold,
    fontSize: 12,
    color: palette.ink,
  },
  execText: {
    flex: 1,
    fontFamily: fonts.sansMedium,
    fontSize: 13,
    lineHeight: 18,
    color: palette.inkSecondary,
  },
  casRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
  },
  casIconWrap: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: palette.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  casTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
  },
  casSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 1,
  },
  dividerDark: {
    height: 1,
    backgroundColor: '#2B3B2B',
  },
  corpusRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  heroValue: {
    fontFamily: fonts.displayBold,
    fontSize: 30,
    letterSpacing: -0.9,
    color: palette.surface,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  heroActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 4,
  },
  driftRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: palette.warningSoft,
    borderWidth: 1,
    borderColor: '#EAD4B2',
    borderRadius: radius.md,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  driftDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: palette.bronze,
  },
  driftRowText: {
    flex: 1,
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
  },
  statGrid: {
    flexDirection: 'row',
    gap: 12,
  },
  statCard: {
    flex: 1,
    padding: 14,
  },
  statLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
  },
  statValue: {
    fontFamily: fonts.displayBold,
    fontSize: 26,
    letterSpacing: -0.8,
    color: palette.ink,
    marginTop: 4,
    fontVariant: ['tabular-nums'],
  },
  statNote: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  linkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
  },
  shieldWrap: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: palette.forestSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  linkTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  linkSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 2,
  },
});
