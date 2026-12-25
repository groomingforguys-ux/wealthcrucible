import React, { useState } from 'react';
import * as Haptics from 'expo-haptics';
import {
  KeyboardAvoidingView,
  Linking,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import {
  API_BASE_URL,
  computeSuitabilityResult,
  DPDP_POLICY_VERSION,
  MFD_ARN,
  MFD_ROLE_LABEL,
  PRIVACY_URL,
  TERMS_URL,
} from '../../lib/mfdConfig';
import { useMfd } from '../../context/MfdContext';
import {
  confirmSignUpWithCognito,
  signInWithCognito,
  signUpWithCognito,
} from '../../services/authStore';
import { postConsentAudit, saveMfdProfile } from '../../services/mfdApi';
import { formatInr } from '../../lib/format';
import { fonts, palette, radius } from '../../theme/tokens';
import type { AuthSession, SuitabilityDraft } from '../../types';
import { ShieldIcon } from '../../components/Icons';
import { AppButton, Card, ConsentCheckbox } from '../../components/Primitives';

interface SaveBasketAuthScreenProps {
  draft: SuitabilityDraft;
  onBack: () => void;
  onSuccess: (session: AuthSession) => Promise<void>;
}

type StepMode = 'signup' | 'confirm' | 'signin';

export const SaveBasketAuthScreen: React.FC<SaveBasketAuthScreenProps> = ({
  draft,
  onBack,
  onSuccess,
}) => {
  const { recordConsent } = useMfd();
  const result = computeSuitabilityResult(draft);

  const [mode, setMode] = useState<StepMode>('signup');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [otp, setOtp] = useState('');
  const [consentChecked, setConsentChecked] = useState(false);
  const [loading, setLoading] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);
  const [info, setInfo] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const finalizeOnboardingSuccess = async (authSession: AuthSession) => {
    const cleanEmail = authSession.email.trim().toLowerCase();
    const cleanName = (authSession.name || name).trim() || undefined;
    const cleanPhone = (authSession.phone || phone).trim() || undefined;

    if (mode === 'signup' || mode === 'confirm') {
      recordConsent('terms_privacy_suitability', true);
      void postConsentAudit({
        email: cleanEmail,
        name: cleanName,
        consent_type: 'terms_privacy_suitability',
        policy_version: DPDP_POLICY_VERSION,
        granted: true,
        basket_id: result.basketId,
        risk_score: result.score,
        suitability_answers: draft as unknown as Record<string, unknown>,
      });

      const encodedName = [
        cleanName || cleanEmail.split('@')[0],
        `[Basket: ${result.basket.name}`,
        `Score: ${result.score}/100`,
        `Horizon: ${result.horizonLabel}`,
        `SIP: ${formatInr(draft.sipInr, true)}`,
        `Lump: ${formatInr(draft.lumpsumInr, true)}]`,
      ]
        .join(' | ')
        .slice(0, 195);

      await fetch(`${API_BASE_URL}/api/v1/waitlist`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: encodedName,
          email: cleanEmail,
          phone: cleanPhone || null,
          interest: 'mutual_funds',
          utm_source: 'mfd_mobile_onboarding',
          lead_tier: draft.lumpsumInr >= 500000 ? 'priority_xray' : 'general',
          xray_total_inr: draft.lumpsumInr > 0 ? draft.lumpsumInr : null,
        }),
      }).catch(() => {
        // Offline-safe
      });
    }

    // Sync matched basket & SIP plan cross-device
    void saveMfdProfile({
      email: cleanEmail,
      name: cleanName,
      phone: cleanPhone,
      basket_id: result.basketId,
      risk_score: result.score,
      horizon_label: result.horizonLabel,
      sip_inr: draft.sipInr,
      lumpsum_inr: draft.lumpsumInr,
      goals: draft.goals,
    });

    setLoading(false);
    setSubmitSuccess(true);
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(
      () => {}
    );
    await new Promise((r) => setTimeout(r, 450));

    await onSuccess({
      ...authSession,
      email: cleanEmail,
      name: cleanName,
      phone: cleanPhone,
      isCognitoAuthed: true,
    });
  };

  const handleSubmit = async () => {
    setError(null);
    setInfo(null);
    const cleanEmail = email.trim().toLowerCase();

    if (mode === 'confirm') {
      if (!otp.trim() || otp.trim().length < 4) {
        setError('Enter the verification code sent to your email.');
        return;
      }
      setLoading(true);
      try {
        await confirmSignUpWithCognito(cleanEmail, otp.trim());
        const session = await signInWithCognito(cleanEmail, password);
        await finalizeOnboardingSuccess(session);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Verification failed. Please check the code and try again.'
        );
      } finally {
        setLoading(false);
      }
      return;
    }

    if (!cleanEmail || !cleanEmail.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    if (!password || password.length < 8) {
      setError('Enter a password of at least 8 characters.');
      return;
    }

    if (mode === 'signin') {
      setLoading(true);
      try {
        const session = await signInWithCognito(cleanEmail, password);
        await finalizeOnboardingSuccess(session);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Sign in failed. Check your email and password.'
        );
      } finally {
        setLoading(false);
      }
      return;
    }

    // Signup flow
    if (!name.trim()) {
      setError('Please enter your full name.');
      return;
    }
    if (!consentChecked) {
      setError('Please confirm the consent checkbox to save your basket.');
      return;
    }

    setLoading(true);
    try {
      const res = await signUpWithCognito(cleanEmail, password);
      if (res.confirmed) {
        const session = await signInWithCognito(cleanEmail, password);
        await finalizeOnboardingSuccess(session);
      } else {
        setMode('confirm');
        setInfo(`We sent a 6-digit verification code to ${cleanEmail}.`);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Could not create your account right now. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      style={styles.root}
    >
      <View style={styles.topBar}>
        <Pressable
          onPress={() => {
            if (mode === 'confirm') {
              setMode('signup');
              setError(null);
              setInfo(null);
            } else {
              onBack();
            }
          }}
          style={styles.backBtn}
        >
          <Text style={styles.backText}>← Back</Text>
        </Pressable>
        <Text style={styles.stepLabel}>Save {result.basket.name} Basket</Text>
      </View>

      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <Card style={styles.feeCard}>
          <View style={styles.feeHeader}>
            <ShieldIcon size={17} color={palette.ink} />
            <Text style={styles.feeTitle}>₹0 fee to you · AMC pays regular trail</Text>
          </View>
        </Card>

        <View style={styles.headingBlock}>
          <Text style={styles.headline}>
            {mode === 'signin'
              ? 'Sign in to save your basket'
              : mode === 'confirm'
              ? 'Verify your email'
              : 'Create your account'}
          </Text>
          <Text style={styles.subline}>
            {mode === 'signin'
              ? `Link your ${result.basket.name} Basket across all your devices.`
              : mode === 'confirm'
              ? `Enter the 6-digit code sent to ${email.trim().toLowerCase()}.`
              : `Save your ${result.basket.name} Basket securely with AWS Cognito.`}
          </Text>
        </View>

        <View style={styles.form}>
          {mode === 'confirm' ? (
            <View>
              <Text style={styles.label}>6-Digit Email Verification Code</Text>
              <TextInput
                value={otp}
                onChangeText={setOtp}
                placeholder="123456"
                placeholderTextColor={palette.inkMuted}
                keyboardType="number-pad"
                style={[styles.input, { fontVariant: ['tabular-nums'] }]}
              />
            </View>
          ) : (
            <>
              {mode === 'signup' ? (
                <View>
                  <Text style={styles.label}>Full Name</Text>
                  <TextInput
                    value={name}
                    onChangeText={setName}
                    placeholder="Enter your name"
                    placeholderTextColor={palette.inkMuted}
                    autoComplete="name"
                    style={styles.input}
                  />
                </View>
              ) : null}

              <View>
                <Text style={styles.label}>Email Address</Text>
                <TextInput
                  value={email}
                  onChangeText={setEmail}
                  placeholder="you@example.com"
                  placeholderTextColor={palette.inkMuted}
                  autoCapitalize="none"
                  keyboardType="email-address"
                  autoComplete="email"
                  style={styles.input}
                />
              </View>

              {mode === 'signup' ? (
                <View>
                  <Text style={styles.label}>Mobile Number (optional)</Text>
                  <TextInput
                    value={phone}
                    onChangeText={setPhone}
                    placeholder="98XXXXXXXX"
                    placeholderTextColor={palette.inkMuted}
                    keyboardType="phone-pad"
                    autoComplete="tel"
                    style={styles.input}
                  />
                </View>
              ) : null}

              <View>
                <Text style={styles.label}>
                  Password {mode === 'signup' ? '(min 8 chars)' : ''}
                </Text>
                <TextInput
                  value={password}
                  onChangeText={setPassword}
                  placeholder="••••••••"
                  placeholderTextColor={palette.inkMuted}
                  secureTextEntry
                  autoCapitalize="none"
                  style={styles.input}
                />
              </View>

              {mode === 'signup' ? (
                <ConsentCheckbox
                  checked={consentChecked}
                  onToggle={() => {
                    setConsentChecked((prev) => !prev);
                    setError(null);
                  }}
                >
                  I agree to Sikka Wealth&apos;s{' '}
                  <Text
                    style={styles.inlineLink}
                    onPress={() => void Linking.openURL(TERMS_URL)}
                  >
                    Terms of Use
                  </Text>{' '}
                  and{' '}
                  <Text
                    style={styles.inlineLink}
                    onPress={() => void Linking.openURL(PRIVACY_URL)}
                  >
                    Privacy Policy
                  </Text>
                  , and consent to processing my suitability inputs to build my
                  mutual fund basket.
                </ConsentCheckbox>
              ) : null}
            </>
          )}

          {info ? <Text style={styles.infoText}>{info}</Text> : null}
          {error ? <Text style={styles.errorText}>{error}</Text> : null}

          <View style={{ gap: 10, marginTop: 8 }}>
            <AppButton
              label={
                mode === 'confirm'
                  ? 'Verify & Continue'
                  : mode === 'signin'
                  ? 'Sign In & Save Basket'
                  : 'Create Account & Save Basket'
              }
              variant="primary"
              loading={loading}
              success={submitSuccess}
              disabled={mode === 'signup' && !consentChecked}
              onPress={() => void handleSubmit()}
            />

            {mode !== 'confirm' ? (
              <Pressable
                onPress={() => {
                  setMode((m) => (m === 'signup' ? 'signin' : 'signup'));
                  setError(null);
                  setInfo(null);
                }}
                style={styles.toggleLink}
              >
                <Text style={styles.toggleText}>
                  {mode === 'signup'
                    ? 'Already have an account? Sign in'
                    : 'New here? Create an account'}
                </Text>
              </Pressable>
            ) : null}
          </View>
        </View>

        <Text selectable style={styles.legalFoot}>
          {MFD_ROLE_LABEL}
          {MFD_ARN ? ` · ${MFD_ARN}` : ''}. No PAN or folio numbers are collected on
          this step.
        </Text>
      </ScrollView>
    </KeyboardAvoidingView>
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
    borderBottomWidth: 1,
    borderBottomColor: palette.border,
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
  stepLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
  },
  content: {
    padding: 20,
    paddingBottom: 32,
    gap: 18,
  },
  feeCard: {
    backgroundColor: palette.surfaceTint,
    borderColor: '#D6E4C9',
    gap: 6,
  },
  feeHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  feeTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  headingBlock: {
    gap: 6,
  },
  headline: {
    fontFamily: fonts.displayBold,
    fontSize: 28,
    letterSpacing: -0.8,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sans,
    fontSize: 13.5,
    lineHeight: 20,
    color: palette.inkSecondary,
  },
  form: {
    gap: 12,
  },
  label: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
    marginBottom: 5,
  },
  input: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fonts.sans,
    fontSize: 14,
    color: palette.ink,
  },
  infoText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.success,
  },
  errorText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.danger,
  },
  toggleLink: {
    alignItems: 'center',
    paddingVertical: 6,
  },
  toggleText: {
    fontFamily: fonts.sansMedium,
    fontSize: 13,
    color: palette.inkSecondary,
    textDecorationLine: 'underline',
  },
  legalFoot: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16,
    color: palette.inkMuted,
  },
  inlineLink: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
    textDecorationLine: 'underline',
  },
});
