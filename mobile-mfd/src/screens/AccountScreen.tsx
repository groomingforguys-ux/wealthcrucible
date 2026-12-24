import React, { useState } from 'react';
import {
  Alert,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useMfd } from '../context/MfdContext';
import {
  DISCLOSURES_URL,
  MFD_ARN,
  MFD_NAME,
  MFD_ROLE_LABEL,
  PRIVACY_URL,
} from '../lib/mfdConfig';
import {
  confirmForgotPasswordWithCognito,
  confirmSignUpWithCognito,
  forgotPasswordWithCognito,
  signInWithCognito,
  signUpWithCognito,
} from '../services/authStore';
import { STAGGER_MS } from '../lib/motion';
import { fonts, palette, radius } from '../theme/tokens';
import { ChevronRightIcon, ShieldIcon } from '../components/Icons';
import { AppButton, Card, Pill } from '../components/Primitives';
import { FadeInView, ScoreRing } from '../components/Motion';

type AuthMode = 'signin' | 'signup' | 'confirm' | 'forgot' | 'reset';

export const AccountScreen: React.FC = () => {
  const {
    session,
    setSession,
    enterGuestMode,
    signOut,
    deleteAccount,
    riskProfile,
    assignedBasket,
    setRiskModalOpen,
    replayOnboarding,
  } = useMfd();

  const [mode, setMode] = useState<AuthMode>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [otp, setOtp] = useState('');
  const [loading, setLoading] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleAuth = async () => {
    setError(null);
    setMessage(null);
    if (!email.trim() || !email.includes('@')) {
      setError('Enter a valid email address.');
      return;
    }
    setLoading(true);
    try {
      if (mode === 'signin') {
        const s = await signInWithCognito(email, password);
        await setSession(s);
        setPassword('');
      } else if (mode === 'signup') {
        const res = await signUpWithCognito(email, password);
        if (res.confirmed) {
          setMessage('Account created. Please sign in.');
          setMode('signin');
        } else {
          setMessage('Verification code sent to your email.');
          setMode('confirm');
        }
      } else if (mode === 'confirm') {
        await confirmSignUpWithCognito(email, otp);
        setMessage('Email confirmed. You can now sign in.');
        setMode('signin');
      } else if (mode === 'forgot') {
        await forgotPasswordWithCognito(email);
        setMessage('Password reset code sent to your email.');
        setMode('reset');
      } else {
        if (!password || password.length < 6) {
          setError('Enter a new password of at least 6 characters.');
          return;
        }
        await confirmForgotPasswordWithCognito(email, otp, password);
        setMessage('Password updated. You can now sign in.');
        setPassword('');
        setOtp('');
        setMode('signin');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setLoading(false);
    }
  };

  const confirmDeleteAccount = () => {
    Alert.alert(
      'Delete Account & Data?',
      'Deleting your account permanently clears local suitability and checklist data, signs you out, and submits an account deletion request. Statutory AMFI/KYC audit records are retained only where required by law.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete Account',
          style: 'destructive',
          onPress: async () => {
            setDeleting(true);
            setError(null);
            try {
              await deleteAccount();
              Alert.alert(
                'Account Deletion Requested',
                'Your local data has been cleared and you have been signed out. Full profile deletion is completed within 7 days.'
              );
            } catch (err) {
              setError(
                err instanceof Error
                  ? err.message
                  : 'Unable to delete account right now.'
              );
            } finally {
              setDeleting(false);
            }
          },
        },
      ]
    );
  };

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View>
        <Text style={styles.title}>Account</Text>
      </View>

      {session ? (
        <Card dark style={styles.sessionCard}>
          <Pill
            label={
              session.isGuest
                ? 'GUEST DEMO MODE'
                : session.isCognitoAuthed
                ? 'SIGNED IN'
                : 'PROFILE SAVED'
            }
            tone={session.isGuest ? 'bronze' : 'acid'}
          />
          <Text style={styles.sessionEmail}>
            {session.name ? `${session.name} · ${session.email}` : session.email}
          </Text>
          <Text style={styles.sessionSub}>
            {session.isGuest
              ? 'Exploring sample data with no PAN or CAS required.'
              : session.isCognitoAuthed
              ? 'Signed in securely.'
              : 'Saved locally with your matched Regular Growth basket.'}
          </Text>
          <View style={styles.sessionActions}>
            <AppButton
              label="Sign Out"
              variant="outline"
              onPress={signOut}
              style={{ flex: 1 }}
            />
          </View>
        </Card>
      ) : (
        <Card style={styles.authCard}>
          <View style={styles.authTabs}>
            <Pressable
              onPress={() => {
                setMode('signin');
                setError(null);
              }}
              style={[styles.authTab, mode === 'signin' && styles.authTabActive]}
            >
              <Text
                style={[
                  styles.authTabText,
                  mode === 'signin' && styles.authTabTextActive,
                ]}
              >
                Sign In
              </Text>
            </Pressable>
            <Pressable
              onPress={() => {
                setMode('signup');
                setError(null);
              }}
              style={[styles.authTab, mode === 'signup' && styles.authTabActive]}
            >
              <Text
                style={[
                  styles.authTabText,
                  mode === 'signup' && styles.authTabTextActive,
                ]}
              >
                Create Account
              </Text>
            </Pressable>
          </View>

          <Text style={styles.label}>Email</Text>
          <TextInput
            value={email}
            onChangeText={setEmail}
            placeholder="you@example.com"
            placeholderTextColor={palette.inkMuted}
            autoCapitalize="none"
            keyboardType="email-address"
            style={styles.input}
          />

          {mode === 'confirm' || mode === 'reset' ? (
            <>
              <Text style={styles.label}>Email Verification Code</Text>
              <TextInput
                value={otp}
                onChangeText={setOtp}
                placeholder="6-digit code"
                placeholderTextColor={palette.inkMuted}
                keyboardType="number-pad"
                style={styles.input}
              />
            </>
          ) : null}

          {mode !== 'confirm' && mode !== 'forgot' ? (
            <>
              <Text style={styles.label}>
                {mode === 'reset' ? 'New Password' : 'Password'}
              </Text>
              <TextInput
                value={password}
                onChangeText={setPassword}
                placeholder={mode === 'reset' ? 'Enter new password' : 'Enter password'}
                placeholderTextColor={palette.inkMuted}
                secureTextEntry
                style={styles.input}
              />
            </>
          ) : null}

          {mode === 'signin' ? (
            <Pressable
              onPress={() => {
                setMode('forgot');
                setError(null);
                setMessage(null);
              }}
              style={styles.forgotLink}
            >
              <Text style={styles.forgotLinkText}>Forgot password?</Text>
            </Pressable>
          ) : null}

          {mode === 'forgot' || mode === 'reset' ? (
            <Pressable
              onPress={() => {
                setMode('signin');
                setError(null);
                setMessage(null);
              }}
              style={styles.forgotLink}
            >
              <Text style={styles.forgotLinkText}>← Back to Sign In</Text>
            </Pressable>
          ) : null}

          {error ? <Text style={styles.errorText}>{error}</Text> : null}
          {message ? <Text style={styles.msgText}>{message}</Text> : null}

          <View style={{ gap: 10, marginTop: 14 }}>
            <AppButton
              label={
                mode === 'signin'
                  ? 'Sign In'
                  : mode === 'signup'
                  ? 'Create Account'
                  : mode === 'confirm'
                  ? 'Confirm Email Code'
                  : mode === 'forgot'
                  ? 'Send Reset Code'
                  : 'Reset Password'
              }
              variant="primary"
              loading={loading}
              onPress={handleAuth}
            />
            <AppButton
              label="Continue in Guest Demo Mode"
              variant="acid"
              onPress={enterGuestMode}
            />
          </View>
        </Card>
      )}

      <FadeInView delay={STAGGER_MS * 2}>
        <Card style={styles.riskCard}>
          <View style={styles.rowBetween}>
            <View style={{ flex: 1, gap: 4 }}>
              <Text style={styles.sectionEyebrow}>Risk profile</Text>
              <Text style={styles.riskScore}>Score {riskProfile.score} / 100</Text>
              <Text style={styles.riskMeta}>
                Horizon: {riskProfile.horizonLabel} · {riskProfile.drawdownComfortLabel}
              </Text>
              <Text style={styles.riskDate}>Updated: {riskProfile.completedAt}</Text>
            </View>
            <ScoreRing
              score={riskProfile.score}
              size={60}
              strokeWidth={5}
              trackColor={palette.surfaceMuted}
              progressColor={palette.ink}
              textColor={palette.ink}
              subColor={palette.inkMuted}
            />
          </View>
          <View style={{ marginTop: 8, flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Pill label={`${assignedBasket.name} Basket`} tone="acid" />
          </View>
          <AppButton
            label="Update Risk Profile"
            variant="outline"
            onPress={() => setRiskModalOpen(true)}
            style={{ marginTop: 10 }}
          />
        </Card>
      </FadeInView>

      <Card style={styles.mfdCard}>
        <View style={styles.mfdHeader}>
          <View style={styles.shieldCircle}>
            <ShieldIcon size={18} color={palette.ink} />
          </View>
          <View style={{ flex: 1 }}>
            <Text style={styles.mfdTitle}>{MFD_ROLE_LABEL}</Text>
            <Text style={styles.mfdSub}>{MFD_NAME}</Text>
          </View>
        </View>
        <View style={styles.arnRow}>
          <Text style={styles.arnLabel}>AMFI ARN</Text>
          <Text style={styles.arnValue}>{MFD_ARN}</Text>
        </View>
        <Text style={styles.mfdCopy}>
          Sikka Mutual Funds distributes Regular Growth mutual fund schemes
          through registered AMFI distribution channels. Commission disclosures
          and scheme offer documents are published on our disclosures page.
        </Text>
      </Card>

      <Pressable
        onPress={() => Linking.openURL(DISCLOSURES_URL)}
        style={styles.linkRow}
      >
        <View style={{ flex: 1 }}>
          <Text style={styles.linkTitle}>Regulatory &amp; Commission Disclosures</Text>
          <Text style={styles.linkSub}>{DISCLOSURES_URL}</Text>
        </View>
        <ChevronRightIcon />
      </Pressable>

      <Pressable
        onPress={() => Linking.openURL(PRIVACY_URL)}
        style={styles.linkRow}
      >
        <View style={{ flex: 1 }}>
          <Text style={styles.linkTitle}>Privacy Policy</Text>
          <Text style={styles.linkSub}>{PRIVACY_URL}</Text>
        </View>
        <ChevronRightIcon />
      </Pressable>

      {__DEV__ ? (
        <AppButton
          label="Replay Onboarding"
          variant="outline"
          onPress={() => void replayOnboarding()}
        />
      ) : null}

      <Card style={styles.dangerCard}>
        <Text style={styles.dangerTitle}>Delete Account</Text>
        <Text style={styles.dangerCopy}>
          Clears local profile data, signs you out, and submits a deletion
          request (completed within 7 days).
        </Text>
        <AppButton
          label="Delete Account"
          variant="danger"
          loading={deleting}
          onPress={confirmDeleteAccount}
          style={{ marginTop: 8 }}
        />
        <Pressable
          onPress={() => Linking.openURL(`${PRIVACY_URL}#delete-account`)}
          style={styles.deleteLinkWrap}
        >
          <Text style={styles.deleteLinkText}>
            View web deletion instructions →
          </Text>
        </Pressable>
      </Card>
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
    paddingBottom: 32,
    gap: 14,
  },
  eyebrow: {
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.8,
    color: palette.bronze,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 28,
    letterSpacing: -0.8,
    color: palette.ink,
  },
  sessionCard: {
    gap: 8,
  },
  sessionEmail: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 16,
    color: palette.surface,
    marginTop: 4,
  },
  sessionSub: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#C7CFC6',
  },
  sessionActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 8,
  },
  authCard: {
    gap: 6,
  },
  authTabs: {
    flexDirection: 'row',
    backgroundColor: palette.surfaceMuted,
    borderRadius: radius.sm,
    padding: 4,
    gap: 4,
    marginBottom: 8,
  },
  authTab: {
    flex: 1,
    paddingVertical: 8,
    borderRadius: radius.xs,
    alignItems: 'center',
  },
  authTabActive: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  authTabText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.inkSecondary,
  },
  authTabTextActive: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
  label: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
    marginTop: 6,
  },
  input: {
    backgroundColor: palette.bg,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 13,
    paddingVertical: 11,
    fontFamily: fonts.sans,
    fontSize: 14,
    color: palette.ink,
  },
  errorText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.danger,
    marginTop: 6,
  },
  msgText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.success,
    marginTop: 6,
  },
  riskCard: {
    gap: 4,
  },
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  sectionEyebrow: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
  },
  riskScore: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.6,
    color: palette.ink,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  riskMeta: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    color: palette.inkSecondary,
  },
  riskDate: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  mfdCard: {
    gap: 10,
  },
  mfdHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  shieldCircle: {
    width: 38,
    height: 38,
    borderRadius: 19,
    backgroundColor: palette.acid,
    alignItems: 'center',
    justifyContent: 'center',
  },
  mfdTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  mfdSub: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: palette.inkMuted,
  },
  arnRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    backgroundColor: palette.bg,
    borderRadius: radius.xs,
    borderWidth: 1,
    borderColor: palette.border,
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  arnLabel: {
    fontFamily: fonts.monoMedium,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  arnValue: {
    fontFamily: fonts.monoMedium,
    fontSize: 11.5,
    color: palette.ink,
  },
  mfdCopy: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 18,
    color: palette.inkSecondary,
  },
  linkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
  },
  linkTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  linkSub: {
    fontFamily: fonts.sans,
    fontSize: 11,
    color: palette.inkMuted,
    marginTop: 2,
  },
  dangerCard: {
    borderColor: 'rgba(162, 54, 42, 0.28)',
    backgroundColor: palette.surface,
    gap: 6,
  },
  dangerEyebrow: {
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.7,
    color: palette.danger,
  },
  dangerTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 15,
    color: palette.ink,
  },
  dangerCopy: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 18,
    color: palette.inkSecondary,
  },
  deleteLinkWrap: {
    marginTop: 4,
    alignSelf: 'flex-start',
  },
  deleteLinkText: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: palette.inkSecondary,
    textDecorationLine: 'underline',
  },
  forgotLink: {
    alignSelf: 'flex-end',
    marginTop: 6,
  },
  forgotLinkText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
    textDecorationLine: 'underline',
  },
});
