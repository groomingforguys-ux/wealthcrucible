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
import { submitBasketRequest } from '../services/mfdApi';
import { fonts, palette, radius } from '../theme/tokens';
import type { TransactionIntent } from '../types';
import { CheckCircleIcon, CloseIcon } from '../components/Icons';
import { AppButton, Pill } from '../components/Primitives';

const INTENTS: TransactionIntent[] = ['SIP', 'Lumpsum', 'Rebalance'];

export const BasketRequestSheet: React.FC = () => {
  const {
    requestSheetBasket,
    requestSheetPrefill,
    closeRequestSheet,
    session,
    portfolio,
    updateChecklist,
  } = useMfd();
  const [intent, setIntent] = useState<TransactionIntent>('SIP');
  const [name, setName] = useState('');
  const [email, setEmail] = useState(session?.email && !session.isGuest ? session.email : '');
  const [phone, setPhone] = useState('');
  const [amount, setAmount] = useState('25000');
  const [note, setNote] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successId, setSuccessId] = useState<string | null>(null);

  useEffect(() => {
    if (requestSheetBasket) {
      setError(null);
      setSuccessId(null);
      setIntent(requestSheetPrefill?.intent || 'SIP');
      setAmount(String(requestSheetPrefill?.amountInr || 25000));
      setNote(requestSheetPrefill?.note || '');
      if (session?.email && !session.isGuest) {
        setEmail(session.email);
      }
      if (session?.name && !session.isGuest) {
        setName(session.name);
      }
    }
  }, [requestSheetBasket, requestSheetPrefill, session]);

  if (!requestSheetBasket) return null;

  const handleSubmit = async () => {
    if (!name.trim()) {
      setError('Please enter your full name.');
      return;
    }
    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    const parsedAmt = Number(amount.replace(/[^0-9]/g, ''));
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
        amountInr: parsedAmt > 0 ? parsedAmt : undefined,
        note: note || undefined,
        totalPortfolioInr: portfolio?.source === 'cas' ? portfolio.totalValueInr : undefined,
      });
      setSuccessId(res.lead_id);
      updateChecklist({ callBooked: true });
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => {});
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
              <Pill label={`${requestSheetBasket.name.toUpperCase()} · REGULAR GROWTH`} tone="acid" />
              <Text style={styles.title}>Request {intent}</Text>
            </View>
            <Pressable onPress={closeRequestSheet} hitSlop={10} style={styles.closeBtn}>
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingBottom: 14 }}>
            {successId ? (
              <View style={styles.successBox}>
                <CheckCircleIcon size={28} color={palette.success} />
                <Text style={styles.successTitle}>Request sent to distribution desk</Text>
                <Text style={styles.successCopy}>
                  Reference ID: {successId}. Our AMFI-registered Mutual Fund
                  Distributor desk will contact you with your scheme order
                  confirmation for the {requestSheetBasket.name} basket.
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
                <Text style={styles.label}>Transaction Type</Text>
                <View style={styles.intentRow}>
                  {INTENTS.map((item) => {
                    const active = intent === item;
                    return (
                      <Pressable
                        key={item}
                        onPress={() => setIntent(item)}
                        style={[styles.intentChip, active && styles.intentChipActive]}
                      >
                        <Text
                          style={[
                            styles.intentText,
                            active && styles.intentTextActive,
                          ]}
                        >
                          {item}
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>

                <Text style={styles.label}>Full Name</Text>
                <TextInput
                  value={name}
                  onChangeText={setName}
                  placeholder="Enter your name"
                  placeholderTextColor={palette.inkMuted}
                  style={styles.input}
                />

                <Text style={styles.label}>Email Address</Text>
                <TextInput
                  value={email}
                  onChangeText={setEmail}
                  placeholder="you@example.com"
                  placeholderTextColor={palette.inkMuted}
                  keyboardType="email-address"
                  autoCapitalize="none"
                  style={styles.input}
                />

                <Text style={styles.label}>Indian Mobile (optional)</Text>
                <TextInput
                  value={phone}
                  onChangeText={setPhone}
                  placeholder="98XXXXXXXX"
                  placeholderTextColor={palette.inkMuted}
                  keyboardType="phone-pad"
                  style={styles.input}
                />

                <Text style={styles.label}>
                  {intent === 'SIP' ? 'Target Monthly SIP (₹)' : 'Estimated Amount (₹)'}
                </Text>
                <TextInput
                  value={amount}
                  onChangeText={setAmount}
                  placeholder="25000"
                  placeholderTextColor={palette.inkMuted}
                  keyboardType="numeric"
                  style={[styles.input, { fontVariant: ['tabular-nums'] }]}
                />

                {note ? (
                  <View style={styles.prefillNote}>
                    <Text style={styles.prefillNoteText}>{note}</Text>
                  </View>
                ) : null}

                {error ? <Text style={styles.errorText}>{error}</Text> : null}

                <Text style={styles.footnote}>
                  Submits directly to Sikka Wealth&apos;s Ops Desk. Mutual fund
                  execution is completed via authorised exchange / RTA links
                  once ARN onboarding is active.
                </Text>

                <AppButton
                  label={`Submit ${intent} Request`}
                  variant="primary"
                  loading={loading}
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
    maxHeight: '88%',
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
    marginBottom: 14,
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
  label: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
    marginBottom: 6,
    marginTop: 12,
  },
  intentRow: {
    flexDirection: 'row',
    gap: 8,
  },
  intentChip: {
    flex: 1,
    paddingVertical: 10,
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
    fontSize: 13,
    color: palette.inkSecondary,
  },
  intentTextActive: {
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
    fontFamily: fonts.serifSemiBold,
    fontSize: 22,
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
});
