import React, { useEffect, useState } from 'react';
import {
  KeyboardAvoidingView,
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
import { useMfd } from '../context/MfdContext';
import { formatInr } from '../lib/format';
import { submitBasketRequest } from '../services/mfdApi';
import { fonts, palette, radius } from '../theme/tokens';
import type { SipDay, TransactionIntent } from '../types';
import { CheckCircleIcon, CloseIcon } from '../components/Icons';
import { AppButton, Pill } from '../components/Primitives';
import { SlidingSegmentedControl } from '../components/Motion';

const INTENTS: TransactionIntent[] = ['SIP', 'Lumpsum', 'Both', 'Rebalance'];
const SIP_DAYS: SipDay[] = [5, 10, 15, 25];

export const BasketRequestSheet: React.FC = () => {
  const {
    requestSheetBasket,
    requestSheetPrefill,
    closeRequestSheet,
    session,
    portfolio,
    updateChecklist,
    setPendingOrder,
  } = useMfd();
  const [intent, setIntent] = useState<TransactionIntent>('SIP');
  const [name, setName] = useState('');
  const [email, setEmail] = useState(session?.email || '');
  const [phone, setPhone] = useState('');
  const [sipAmount, setSipAmount] = useState('25000');
  const [lumpsumAmount, setLumpsumAmount] = useState('100000');
  const [sipDay, setSipDay] = useState<SipDay>(10);
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);
  const [showContactForm, setShowContactForm] = useState(!session?.email);
  const [error, setError] = useState<string | null>(null);
  const [successId, setSuccessId] = useState<string | null>(null);

  useEffect(() => {
    if (requestSheetBasket) {
      setError(null);
      setSuccessId(null);
      setSubmitSuccess(false);
      setShowContactForm(!session?.email);
      const nextIntent = requestSheetPrefill?.intent || 'SIP';
      setIntent(nextIntent);
      setSipAmount(
        String(
          requestSheetPrefill?.sipAmountInr ||
            (nextIntent !== 'Lumpsum' ? requestSheetPrefill?.amountInr : undefined) ||
            25000
        )
      );
      setLumpsumAmount(
        String(
          requestSheetPrefill?.lumpsumAmountInr ||
            (nextIntent === 'Lumpsum' ? requestSheetPrefill?.amountInr : undefined) ||
            100000
        )
      );
      setSipDay(requestSheetPrefill?.sipDayOfMonth || 10);
      setNote(requestSheetPrefill?.note || '');
      if (session?.email) {
        setEmail(session.email);
      }
      if (session?.name) {
        setName(session.name);
      }
    }
  }, [requestSheetBasket, requestSheetPrefill, session]);

  if (!requestSheetBasket) return null;

  const showSipInput = intent === 'SIP' || intent === 'Both';
  const showLumpInput = intent === 'Lumpsum' || intent === 'Both' || intent === 'Rebalance';
  const previewSipVal = showSipInput ? Number(sipAmount.replace(/[^0-9]/g, '')) || 0 : 0;
  const previewLumpVal = showLumpInput ? Number(lumpsumAmount.replace(/[^0-9]/g, '')) || 0 : 0;
  const previewTotal = previewSipVal > 0 ? previewSipVal : previewLumpVal;

  const handleSubmit = async () => {
    if (!name.trim()) {
      setError('Please enter your full name.');
      return;
    }
    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    const parsedSip = Number(sipAmount.replace(/[^0-9]/g, ''));
    const parsedLump = Number(lumpsumAmount.replace(/[^0-9]/g, ''));

    if (showSipInput && parsedSip < 500) {
      setError('Enter a monthly SIP of at least ₹500.');
      return;
    }
    if (intent === 'Lumpsum' && parsedLump < 1000) {
      setError('Enter a lumpsum amount of at least ₹1,000.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const res = await submitBasketRequest({
        name: name.trim(),
        email: email.trim(),
        phone: phone.trim() || undefined,
        basketId: requestSheetBasket.id,
        basketName: requestSheetBasket.name,
        intent,
        amountInr: showSipInput ? parsedSip : parsedLump,
        sipAmountInr: showSipInput ? parsedSip : undefined,
        lumpsumAmountInr: showLumpInput ? parsedLump : undefined,
        sipDayOfMonth: showSipInput ? sipDay : undefined,
        note: note || undefined,
        totalPortfolioInr: portfolio?.source === 'cas' ? portfolio.totalValueInr : undefined,
      });

      await setPendingOrder({
        basketId: requestSheetBasket.id,
        basketName: requestSheetBasket.name,
        intent,
        sipAmountInr: showSipInput ? parsedSip : undefined,
        lumpsumAmountInr: showLumpInput ? parsedLump : undefined,
        sipDayOfMonth: showSipInput ? sipDay : undefined,
        leadId: res.lead_id,
        submittedAt: new Date().toLocaleDateString('en-IN', {
          day: 'numeric',
          month: 'short',
          year: 'numeric',
        }),
      });

      setLoading(false);
      setSubmitSuccess(true);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
      await new Promise((r) => setTimeout(r, 450));
      setSuccessId(res.lead_id);
      updateChecklist({ callBooked: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Submission failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      visible={Boolean(requestSheetBasket)}
      animationType="slide"
      transparent
      onRequestClose={closeRequestSheet}
    >
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={styles.backdrop}
      >
        <View style={styles.sheet}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Pill label={`${requestSheetBasket.name} Basket`} tone="acid" />
              <Text style={styles.title}>
                {intent === 'Both'
                  ? 'Start SIP + Lumpsum'
                  : intent === 'SIP'
                  ? 'Start Monthly SIP'
                  : intent === 'Lumpsum'
                  ? 'Invest Lumpsum'
                  : 'Request Rebalance'}
              </Text>
            </View>
            <Pressable onPress={closeRequestSheet} hitSlop={10} style={styles.closeBtn}>
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingBottom: 14 }}>
            {successId ? (
              <View style={styles.successBox}>
                <CheckCircleIcon size={28} color={palette.success} />
                <Text style={styles.successTitle}>Plan submitted</Text>
                <Text style={styles.successCopy}>
                  Ref #{successId}. Official BSE StAR MF / MFU payment &amp;
                  eMandate link will be sent to {email.trim()} for your{' '}
                  {requestSheetBasket.name} Basket
                  {showSipInput ? ` (${formatInr(Number(sipAmount.replace(/[^0-9]/g, '')))}/mo on ${sipDay}th)` : ''}
                  .
                </Text>
                <AppButton
                  label="Done"
                  variant="primary"
                  onPress={closeRequestSheet}
                  style={{ marginTop: 14, width: '100%' }}
                />
              </View>
            ) : (
              <>
                <Text style={styles.label}>Investment mode</Text>
                <SlidingSegmentedControl
                  options={[
                    { value: 'SIP', label: 'Monthly SIP' },
                    { value: 'Lumpsum', label: 'Lumpsum' },
                    { value: 'Both', label: 'Both' },
                    { value: 'Rebalance', label: 'Rebalance' },
                  ]}
                  value={intent}
                  onChange={setIntent}
                />

                {session?.email && !showContactForm ? (
                  <Pressable
                    onPress={() => setShowContactForm(true)}
                    style={styles.contactSummary}
                  >
                    <Text style={styles.contactSummaryText} numberOfLines={1}>
                      Confirming as{' '}
                      <Text style={styles.contactSummaryBold}>
                        {name.trim() || session.name || session.email}
                      </Text>
                    </Text>
                    <Text style={styles.contactEditLink}>Edit</Text>
                  </Pressable>
                ) : (
                  <>
                    <Text style={styles.label}>Full name</Text>
                    <TextInput
                      value={name}
                      onChangeText={setName}
                      placeholder="Enter your name"
                      placeholderTextColor={palette.inkMuted}
                      style={styles.input}
                    />

                    <Text style={styles.label}>Email address</Text>
                    <TextInput
                      value={email}
                      onChangeText={setEmail}
                      placeholder="you@example.com"
                      placeholderTextColor={palette.inkMuted}
                      keyboardType="email-address"
                      autoCapitalize="none"
                      style={styles.input}
                    />

                    <Text style={styles.label}>Indian mobile (optional)</Text>
                    <TextInput
                      value={phone}
                      onChangeText={setPhone}
                      placeholder="98XXXXXXXX"
                      placeholderTextColor={palette.inkMuted}
                      keyboardType="phone-pad"
                      style={styles.input}
                    />
                  </>
                )}

                {showSipInput ? (
                  <>
                    <Text style={styles.label}>Monthly SIP (₹)</Text>
                    <TextInput
                      value={sipAmount}
                      onChangeText={setSipAmount}
                      placeholder="25000"
                      placeholderTextColor={palette.inkMuted}
                      keyboardType="numeric"
                      style={[styles.input, { fontVariant: ['tabular-nums'] }]}
                    />

                    <Text style={styles.label}>SIP debit date</Text>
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
                            style={[styles.dayChip, active && styles.dayChipActive]}
                          >
                            <Text
                              style={[
                                styles.dayText,
                                active && styles.dayTextActive,
                              ]}
                            >
                              {d}th
                            </Text>
                          </Pressable>
                        );
                      })}
                    </View>
                  </>
                ) : null}

                {showLumpInput ? (
                  <>
                    <Text style={styles.label}>
                      {intent === 'Both'
                        ? 'Initial Lumpsum (₹)'
                        : intent === 'Rebalance'
                        ? 'Estimated Amount (₹)'
                        : 'Lumpsum Amount (₹)'}
                    </Text>
                    <TextInput
                      value={lumpsumAmount}
                      onChangeText={setLumpsumAmount}
                      placeholder="100000"
                      placeholderTextColor={palette.inkMuted}
                      keyboardType="numeric"
                      style={[styles.input, { fontVariant: ['tabular-nums'] }]}
                    />
                  </>
                ) : null}

                {previewTotal > 0 ? (
                  <View style={styles.splitPreviewBox}>
                    <View style={styles.splitPreviewHead}>
                      <Text style={styles.splitPreviewTitle}>
                        Sleeve split ({showSipInput ? 'monthly' : 'one-time'})
                      </Text>
                      <Text style={styles.splitPreviewTotal}>
                        {formatInr(previewTotal)}
                      </Text>
                    </View>
                    {requestSheetBasket.schemes.map((s) => (
                      <View key={s.name} style={styles.splitPreviewRow}>
                        <Text style={styles.splitPreviewCat} numberOfLines={1}>
                          {s.category}
                        </Text>
                        <Text style={styles.splitPreviewAmt}>
                          {s.weightPct}% · {formatInr(Math.round((previewTotal * s.weightPct) / 100))}
                        </Text>
                      </View>
                    ))}
                  </View>
                ) : null}

                {note ? (
                  <View style={styles.prefillNote}>
                    <Text style={styles.prefillNoteText}>{note}</Text>
                  </View>
                ) : null}

                {error ? <Text style={styles.errorText}>{error}</Text> : null}

                <Text style={styles.footnote}>
                  Executes via official BSE StAR MF / MFU payment &amp; eMandate
                  link. Sikka never holds your funds.
                </Text>

                <AppButton
                  label={
                    intent === 'Both'
                      ? 'Submit SIP + Lumpsum Plan'
                      : `Submit ${intent} Request`
                  }
                  variant="primary"
                  loading={loading}
                  success={submitSuccess}
                  onPress={handleSubmit}
                />
              </>
            )}
          </ScrollView>
        </View>
      </KeyboardAvoidingView>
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
    paddingBottom: Platform.OS === 'ios' ? 32 : 22,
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
    marginBottom: 12,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 23,
    letterSpacing: -0.6,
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
  label: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
    marginBottom: 6,
    marginTop: 11,
  },
  intentRow: {
    flexDirection: 'row',
    gap: 6,
  },
  intentChip: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    backgroundColor: palette.surface,
    alignItems: 'center',
  },
  intentChipActive: {
    backgroundColor: palette.ink,
    borderColor: palette.ink,
  },
  intentText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.inkSecondary,
  },
  intentTextActive: {
    color: palette.acid,
  },
  dayRow: {
    flexDirection: 'row',
    gap: 8,
  },
  dayChip: {
    flex: 1,
    paddingVertical: 8,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    backgroundColor: palette.surface,
    alignItems: 'center',
  },
  dayChipActive: {
    backgroundColor: palette.ink,
    borderColor: palette.ink,
  },
  dayText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  dayTextActive: {
    color: palette.acid,
  },
  input: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 14,
    paddingVertical: 11,
    fontFamily: fonts.sans,
    fontSize: 14,
    color: palette.ink,
  },
  errorText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.danger,
    marginTop: 10,
  },
  prefillNote: {
    backgroundColor: palette.surfaceMuted,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: palette.border,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginTop: 12,
  },
  prefillNoteText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    lineHeight: 17,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  footnote: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16,
    color: palette.inkMuted,
    marginTop: 12,
    marginBottom: 14,
  },
  successBox: {
    backgroundColor: palette.successSoft,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: '#C2DEC9',
    padding: 20,
    alignItems: 'center',
  },
  successTitle: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.5,
    color: palette.ink,
    marginTop: 10,
    textAlign: 'center',
  },
  successCopy: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
    textAlign: 'center',
    marginTop: 8,
  },
  contactSummary: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.sm,
    paddingHorizontal: 13,
    paddingVertical: 11,
    marginTop: 12,
  },
  contactSummaryText: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 12.5,
    color: palette.inkSecondary,
  },
  contactSummaryBold: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
  contactEditLink: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.ink,
    textDecorationLine: 'underline',
  },
  splitPreviewBox: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.sm,
    padding: 12,
    marginTop: 12,
    gap: 5,
  },
  splitPreviewHead: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 2,
  },
  splitPreviewTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  splitPreviewTotal: {
    fontFamily: fonts.sansBold,
    fontSize: 11.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  splitPreviewRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 8,
  },
  splitPreviewCat: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
  },
  splitPreviewAmt: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
});
