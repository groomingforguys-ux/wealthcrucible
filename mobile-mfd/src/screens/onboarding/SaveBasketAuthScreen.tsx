import React, { useState } from 'react';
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
import { postConsentAudit } from '../../services/mfdApi';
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

export const SaveBasketAuthScreen: React.FC<SaveBasketAuthScreenProps> = ({
  draft,
  onBack,
  onSuccess,
}) => {
  const { recordConsent } = useMfd();
  const result = computeSuitabilityResult(draft);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [consentChecked, setConsentChecked] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const syncLeadAndContinue = async () => {
    setError(null);
    if (!name.trim()) {
      setError('Please enter your full name.');
      return;
    }
    if (!email.trim() || !email.includes('@')) {
      setError('Please enter a valid email address.');
      return;
    }
    if (!consentChecked) {
      setError('Please confirm the consent checkbox to save your basket.');
      return;
    }

    setLoading(true);
    try {
      const cleanEmail = email.trim().toLowerCase();
      const cleanName = name.trim();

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

      // Sync suitability result + matched basket to Ops CRM endpoint on api.sikkawealth.com
      const encodedName = [
        cleanName,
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
          phone: phone.trim() || null,
          interest: 'mutual_funds',
          utm_source: 'mfd_mobile_onboarding',
          lead_tier: draft.lumpsumInr >= 500000 ? 'priority_xray' : 'general',
          xray_total_inr: draft.lumpsumInr > 0 ? draft.lumpsumInr : null,
        }),
      }).catch(() => {
        // Allow offline completion even if network drops temporarily
      });

      await onSuccess({
        accessToken: '',
        email: cleanEmail,
        name: cleanName,
        phone: phone.trim() || undefined,
        isCognitoAuthed: false,
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Could not save your basket right now. Please try again.'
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
        <Pressable onPress={onBack} style={styles.backBtn}>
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
          <Text style={styles.headline}>Save your basket</Text>
          <Text style={styles.subline}>
            Save your {result.basket.name} Basket to revisit anytime.
          </Text>
        </View>

        <View style={styles.form}>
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
            , and consent to processing my suitability inputs to build my mutual
            fund basket.
          </ConsentCheckbox>

          {error ? <Text style={styles.errorText}>{error}</Text> : null}

          <View style={{ gap: 10, marginTop: 8 }}>
            <AppButton
              label="Save My Basket & Continue"
              variant="primary"
              loading={loading}
              disabled={!consentChecked}
              onPress={() => void syncLeadAndContinue()}
            />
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
  feeBody: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    lineHeight: 18,
    color: palette.inkSecondary,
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
  errorText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.danger,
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
