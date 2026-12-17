import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import { deleteMyAccount, upsertMyRailAccount } from '../services/wealthApi';
import { TOKENS } from '../theme/tokens';

export const AccountCustodySheet: React.FC = () => {
  const {
    accountSheetOpen,
    closeAccountSheet,
    session,
    summary,
    signIn,
    signUp,
    signInWithToken,
    signOut,
    reloadSummary,
  } = useWealth();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [bearerInput, setBearerInput] = useState('');
  const [railType, setRailType] = useState<'BSE_STAR_MF' | 'DHAN' | 'ZERODHA'>('BSE_STAR_MF');
  const [railRef, setRailRef] = useState('');
  const [mandateId, setMandateId] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  async function handleSignIn() {
    setErr(null);
    setMsg(null);
    try {
      await signIn(email.trim(), password);
      setMsg('Signed in cleanly.');
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Sign-in failed');
    }
  }

  async function handleSignUp() {
    setErr(null);
    setMsg(null);
    try {
      await signUp(email.trim(), password);
      setMsg('Account created.');
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Sign-up failed');
    }
  }

  async function handleTokenSignIn() {
    if (!bearerInput.trim()) return;
    setErr(null);
    setMsg(null);
    try {
      await signInWithToken(bearerInput.trim(), email.trim() || 'client@sikkawealth.com');
      setBearerInput('');
      setMsg('Session token stored securely.');
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Token sign-in failed');
    }
  }

  async function handleLinkRail() {
    if (!railRef.trim()) return;
    setErr(null);
    setMsg(null);
    try {
      await upsertMyRailAccount({
        rail_type: railType,
        external_account_ref: railRef.trim(),
        mandate_id: mandateId.trim() || null,
        mandate_status: mandateId.trim() ? 'ACTIVE' : 'NONE',
        kyc_status: 'VERIFIED',
      });
      await reloadSummary();
      setRailRef('');
      setMandateId('');
      setMsg(`Linked ${railType} account cleanly.`);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Failed to link rail account');
    }
  }

  return (
    <Modal visible={accountSheetOpen} animationType="slide" presentationStyle="pageSheet">
      <View style={styles.container}>
        <View style={styles.topBar}>
          <Text style={styles.topTitle}>Account, Custody &amp; Rails</Text>
          <Pressable onPress={closeAccountSheet} style={styles.closeBtn}>
            <Text style={styles.closeText}>Close</Text>
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.content}>
          {msg && <Text style={styles.okText}>{msg}</Text>}
          {err && <Text style={styles.errText}>{err}</Text>}

          {!session ? (
            <View style={styles.card}>
              <Text style={styles.cardTitle}>Sign In (AWS Cognito)</Text>
              <TextInput value={email} onChangeText={setEmail} placeholder="Email" autoCapitalize="none" style={styles.input} />
              <TextInput secureTextEntry value={password} onChangeText={setPassword} placeholder="Password" style={styles.input} />
              <View style={styles.rowBtns}>
                <Pressable onPress={handleSignIn} style={styles.primaryBtn}>
                  <Text style={styles.primaryBtnText}>Sign In</Text>
                </Pressable>
                <Pressable onPress={handleSignUp} style={styles.secondaryBtn}>
                  <Text style={styles.secondaryBtnText}>Sign Up</Text>
                </Pressable>
              </View>
              <Text style={styles.muted}>Or paste verified Bearer JWT (dev/QA):</Text>
              <TextInput value={bearerInput} onChangeText={setBearerInput} placeholder="eyJhbGci..." style={styles.input} />
              <Pressable onPress={handleTokenSignIn} style={styles.secondaryBtn}>
                <Text style={styles.secondaryBtnText}>Use Bearer JWT</Text>
              </Pressable>
            </View>
          ) : (
            <>
              <View style={styles.card}>
                <Text style={styles.cardTitle}>Signed in as {session.email}</Text>
                <Text style={styles.muted}>
                  Mode: {summary?.client_profile?.regulatory_mode ?? 'Not configured'} · KYC: {summary?.client_profile?.kyc_verified ? 'Verified' : 'Pending'}
                </Text>
                <Pressable onPress={signOut} style={styles.secondaryBtn}>
                  <Text style={styles.secondaryBtnText}>Sign Out</Text>
                </Pressable>
                {!confirmDelete ? (
                  <Pressable onPress={() => setConfirmDelete(true)} style={styles.secondaryBtn}>
                    <Text style={[styles.secondaryBtnText, { color: '#991B1B' }]}>Delete Account</Text>
                  </Pressable>
                ) : (
                  <View style={styles.rowBtns}>
                    <Pressable
                      disabled={deleting}
                      onPress={async () => {
                        setErr(null);
                        setDeleting(true);
                        try {
                          await deleteMyAccount();
                          await signOut();
                          setConfirmDelete(false);
                          setMsg('Account PII anonymized. Statutory SEBI audit logs retained.');
                        } catch (e: unknown) {
                          setErr(e instanceof Error ? e.message : 'Account deletion failed');
                        } finally {
                          setDeleting(false);
                        }
                      }}
                      style={[styles.secondaryBtn, { backgroundColor: '#FEE2E2', opacity: deleting ? 0.6 : 1 }]}
                    >
                      <Text style={[styles.secondaryBtnText, { color: '#991B1B' }]}>
                        {deleting ? 'Deleting...' : 'Confirm Permanent Delete'}
                      </Text>
                    </Pressable>
                    <Pressable onPress={() => setConfirmDelete(false)} style={styles.secondaryBtn}>
                      <Text style={styles.secondaryBtnText}>Cancel</Text>
                    </Pressable>
                  </View>
                )}
              </View>

              <View style={styles.card}>
                <Text style={styles.cardTitle}>Connected Execution Rails</Text>
                {summary?.rail_accounts?.length ? (
                  summary.rail_accounts.map((r) => (
                    <Text key={r.id} style={styles.muted}>
                      • {r.rail_type}: {r.masked_ref} ({r.kyc_status})
                    </Text>
                  ))
                ) : (
                  <Text style={styles.muted}>No MF UCC or Demat broker linked yet.</Text>
                )}

                <View style={styles.rowBtns}>
                  {(['BSE_STAR_MF', 'DHAN', 'ZERODHA'] as const).map((rt) => (
                    <Pressable
                      key={rt}
                      onPress={() => setRailType(rt)}
                      style={[styles.pill, railType === rt && styles.pillActive]}
                    >
                      <Text style={[styles.pillText, railType === rt && styles.pillTextActive]}>{rt}</Text>
                    </Pressable>
                  ))}
                </View>
                <TextInput value={railRef} onChangeText={setRailRef} placeholder="BSE UCC / Broker Client ID" style={styles.input} />
                <TextInput value={mandateId} onChangeText={setMandateId} placeholder="eNACH / UPI AutoPay Mandate ID (optional)" style={styles.input} />
                <Pressable onPress={handleLinkRail} style={styles.primaryBtn}>
                  <Text style={styles.primaryBtnText}>Link Execution Rail</Text>
                </Pressable>
              </View>
            </>
          )}

          <View style={styles.card}>
            <Text style={styles.cardTitle}>SEBI Custody &amp; Regulatory Disclosure</Text>
            <Text style={styles.muted}>
              Sikka Wealth never holds client funds or securities. Equities &amp; ETFs reside in your own CDSL/NSDL Demat; Mutual Funds reside in your own RTA folios. DISTRIBUTOR (MFD Regular) and ADVISORY (RIA/RA Direct) mandates are strictly isolated.
            </Text>
          </View>
        </ScrollView>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: TOKENS.colors.groupedFill },
  topBar: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 18, backgroundColor: '#FFFFFF', borderBottomWidth: 1, borderBottomColor: 'rgba(24,36,24,0.1)' },
  topTitle: { fontSize: 17, fontWeight: '700', color: TOKENS.colors.textPrimary },
  closeBtn: { paddingHorizontal: 12, paddingVertical: 6, backgroundColor: TOKENS.colors.groupedFill, borderRadius: 999 },
  closeText: { fontSize: 12, fontWeight: '600' },
  content: { padding: 20, gap: 14, paddingBottom: 60 },
  okText: { fontSize: 12, fontWeight: '600', color: '#065F46', backgroundColor: '#ECFDF5', padding: 10, borderRadius: 10 },
  errText: { fontSize: 12, fontWeight: '600', color: '#991B1B', backgroundColor: '#FEF2F2', padding: 10, borderRadius: 10 },
  card: { backgroundColor: '#FFFFFF', borderRadius: 18, padding: 16, gap: 10, borderWidth: 1, borderColor: 'rgba(24,36,24,0.1)' },
  cardTitle: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  muted: { fontSize: 12, color: TOKENS.colors.textSecondary, lineHeight: 18 },
  input: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 10, borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)', paddingHorizontal: 12, paddingVertical: 9, fontSize: 13 },
  rowBtns: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  primaryBtn: { backgroundColor: TOKENS.colors.darkCard, borderRadius: 999, paddingHorizontal: 16, paddingVertical: 10, alignItems: 'center' },
  primaryBtnText: { color: '#DFF264', fontSize: 12, fontWeight: '700' },
  secondaryBtn: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 999, paddingHorizontal: 14, paddingVertical: 10, alignItems: 'center' },
  secondaryBtnText: { color: TOKENS.colors.textPrimary, fontSize: 12, fontWeight: '600' },
  pill: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: 999, borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)' },
  pillActive: { backgroundColor: TOKENS.colors.darkCard, borderColor: TOKENS.colors.darkCard },
  pillText: { fontSize: 11, fontWeight: '600', color: TOKENS.colors.textPrimary },
  pillTextActive: { color: '#DFF264' },
});
