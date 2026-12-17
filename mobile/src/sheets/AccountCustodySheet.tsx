import React, { useEffect, useState } from 'react';
import {
  Linking,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import {
  addMyBank,
  type ClientBankAccount,
  createMyHousehold,
  deleteMyAccount,
  fetchMyBanks,
  fetchMyHousehold,
  fetchOnboardingStatus,
  fetchPublicDisclosures,
  type HouseholdResponse,
  type OnboardingGateStatus,
  type PublicDisclosuresResponse,
  requestIpsEmail,
  upsertMyRailAccount,
} from '../services/wealthApi';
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
  const [onboarding, setOnboarding] = useState<OnboardingGateStatus | null>(null);
  const [sendingIps, setSendingIps] = useState(false);
  const [banks, setBanks] = useState<ClientBankAccount[]>([]);
  const [bankHolder, setBankHolder] = useState('');
  const [bankAcct, setBankAcct] = useState('');
  const [bankIfsc, setBankIfsc] = useState('');
  const [bankName, setBankName] = useState('');
  const [household, setHousehold] = useState<HouseholdResponse | null>(null);
  const [hhName, setHhName] = useState('');
  const [memberName, setMemberName] = useState('');
  const [memberRelation, setMemberRelation] = useState<'SPOUSE' | 'PARENT' | 'CHILD'>('SPOUSE');
  const [memberPan, setMemberPan] = useState('');
  const [creatingHh, setCreatingHh] = useState(false);
  const [disclosures, setDisclosures] = useState<PublicDisclosuresResponse | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!accountSheetOpen) return;
    fetchPublicDisclosures().then(setDisclosures).catch(() => null);
    if (!session) {
      setOnboarding(null);
      setBanks([]);
      setHousehold(null);
      return;
    }
    fetchOnboardingStatus().then(setOnboarding).catch(() => null);
    fetchMyBanks().then(setBanks).catch(() => null);
    fetchMyHousehold().then(setHousehold).catch(() => null);
  }, [accountSheetOpen, session]);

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

  async function handleRequestIps() {
    setErr(null);
    setMsg(null);
    setSendingIps(true);
    try {
      const res = await requestIpsEmail(session?.email);
      const updated = await fetchOnboardingStatus().catch(() => null);
      if (updated) setOnboarding(updated);
      setMsg(`IPS PDF generated & recorded (${res.onboarding_status}).`);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Failed to send IPS PDF');
    } finally {
      setSendingIps(false);
    }
  }

  async function handleCreateHousehold() {
    if (!hhName.trim()) return;
    setErr(null);
    setMsg(null);
    setCreatingHh(true);
    try {
      const members = memberName.trim() && memberPan.trim()
        ? [{ full_name: memberName.trim(), relationship_type: memberRelation, pan: memberPan.trim().toUpperCase() }]
        : [];
      const res = await createMyHousehold({ household_name: hhName.trim(), members });
      const updated = await fetchMyHousehold().catch(() => null);
      if (updated) setHousehold(updated);
      setHhName('');
      setMemberName('');
      setMemberPan('');
      setMsg(`Created household "${res.household_name}" (${res.member_count} linked member${res.member_count === 1 ? '' : 's'}).`);
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Failed to create household');
    } finally {
      setCreatingHh(false);
    }
  }

  async function handleAddBank() {
    if (!bankHolder.trim() || !bankAcct.trim() || !bankIfsc.trim() || !bankName.trim()) return;
    setErr(null);
    setMsg(null);
    try {
      await addMyBank({
        account_holder_name: bankHolder.trim(),
        account_number: bankAcct.trim(),
        ifsc: bankIfsc.trim().toUpperCase(),
        bank_name: bankName.trim(),
        is_primary: banks.length === 0,
      });
      const refreshed = await fetchMyBanks();
      setBanks(refreshed);
      setBankHolder('');
      setBankAcct('');
      setBankIfsc('');
      setBankName('');
      setMsg('Bank account encrypted & linked.');
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : 'Failed to link bank account');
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

              <View style={styles.card}>
                <Text style={styles.cardTitle}>SEBI Pre-Advice Gate</Text>
                <Text style={styles.muted}>
                  Status: {onboarding?.onboarding_status ?? 'Loading...'} · KRA: {onboarding?.kra_status ?? '—'} · eSign: {onboarding?.esign_status ?? '—'}
                </Text>
                <Text style={styles.muted}>
                  IPS Delivery: {onboarding?.ips_emailed_at ? 'Delivered' : 'Pending'}
                </Text>
                <Pressable
                  disabled={sendingIps}
                  onPress={handleRequestIps}
                  style={[styles.secondaryBtn, { opacity: sendingIps ? 0.6 : 1 }]}
                >
                  <Text style={styles.secondaryBtnText}>
                    {sendingIps ? 'Sending IPS PDF...' : 'Email My IPS & Risk Profile PDF'}
                  </Text>
                </Pressable>
              </View>

              <View style={styles.card}>
                <Text style={styles.cardTitle}>Linked Bank Accounts ({banks.length})</Text>
                {banks.length > 0 ? (
                  banks.map((b) => (
                    <Text key={b.id} style={styles.muted}>
                      • {b.bank_name} {b.account_masked} ({b.ifsc}){b.is_primary ? ' · Primary' : ''}
                    </Text>
                  ))
                ) : (
                  <Text style={styles.muted}>No bank account linked yet for payouts &amp; mandates.</Text>
                )}
                <TextInput value={bankHolder} onChangeText={setBankHolder} placeholder="Account Holder Name" style={styles.input} />
                <TextInput value={bankAcct} onChangeText={setBankAcct} placeholder="Account Number" keyboardType="numeric" style={styles.input} />
                <TextInput value={bankIfsc} onChangeText={setBankIfsc} placeholder="IFSC (e.g. HDFC0001234)" autoCapitalize="characters" style={styles.input} />
                <TextInput value={bankName} onChangeText={setBankName} placeholder="Bank Name (e.g. HDFC Bank)" style={styles.input} />
                <Pressable onPress={handleAddBank} style={styles.primaryBtn}>
                  <Text style={styles.primaryBtnText}>Link Bank Account</Text>
                </Pressable>
              </View>

              <View style={styles.card}>
                <Text style={styles.cardTitle}>Family Household (SEBI Fee Cap &amp; X-Ray)</Text>
                {household?.household ? (
                  <>
                    <Text style={styles.muted}>
                      Household: {household.household.household_name}
                    </Text>
                    {household.members.length > 0 ? (
                      household.members.map((m) => (
                        <Text key={m.id} style={styles.muted}>
                          • {m.full_name} ({m.relationship_type}) · PAN hash {m.pan_hash_prefix}…
                        </Text>
                      ))
                    ) : (
                      <Text style={styles.muted}>Primary member active; family X-Ray enabled.</Text>
                    )}
                  </>
                ) : (
                  <>
                    <Text style={styles.muted}>
                      Group family members under one SEBI ₹1.51L fee cap and unlock combined Family X-Ray.
                    </Text>
                    <TextInput value={hhName} onChangeText={setHhName} placeholder="Household Name (e.g. Gupta Family)" style={styles.input} />
                    <TextInput value={memberName} onChangeText={setMemberName} placeholder="Family Member Full Name (optional)" style={styles.input} />
                    <View style={styles.rowBtns}>
                      {(['SPOUSE', 'PARENT', 'CHILD'] as const).map((rel) => (
                        <Pressable
                          key={rel}
                          onPress={() => setMemberRelation(rel)}
                          style={[styles.pill, memberRelation === rel && styles.pillActive]}
                        >
                          <Text style={[styles.pillText, memberRelation === rel && styles.pillTextActive]}>{rel}</Text>
                        </Pressable>
                      ))}
                    </View>
                    <TextInput value={memberPan} onChangeText={setMemberPan} placeholder="Member PAN (hashed server-side, optional)" autoCapitalize="characters" style={styles.input} />
                    <Pressable
                      disabled={creatingHh}
                      onPress={handleCreateHousehold}
                      style={[styles.primaryBtn, { opacity: creatingHh ? 0.6 : 1 }]}
                    >
                      <Text style={styles.primaryBtnText}>
                        {creatingHh ? 'Creating Household...' : 'Create Family Household'}
                      </Text>
                    </Pressable>
                  </>
                )}
              </View>
            </>
          )}

          <View style={styles.card}>
            <Text style={styles.cardTitle}>SEBI Custody &amp; Regulatory Disclosure</Text>
            {disclosures ? (
              <>
                <Text style={styles.muted}>
                  {disclosures.entity_name} · SEBI Reg: {disclosures.sebi_reg_number} · BASL: {disclosures.basl_membership_id}
                </Text>
                <Text style={styles.muted}>
                  Principal Officer: {disclosures.principal_officer_name} ({disclosures.principal_officer_email})
                </Text>
                <Text style={styles.muted}>
                  Grievance Officer: {disclosures.grievance_officer_name} ({disclosures.grievance_officer_email})
                </Text>
                <View style={styles.rowBtns}>
                  <Pressable
                    onPress={() => void Linking.openURL(disclosures.scores_url || 'https://scores.sebi.gov.in/')}
                    style={styles.secondaryBtn}
                  >
                    <Text style={styles.secondaryBtnText}>SCORES 2.0</Text>
                  </Pressable>
                  <Pressable
                    onPress={() => void Linking.openURL(disclosures.smart_odr_url || 'https://smartodr.in/')}
                    style={styles.secondaryBtn}
                  >
                    <Text style={styles.secondaryBtnText}>SMART ODR</Text>
                  </Pressable>
                </View>
              </>
            ) : (
              <Text style={styles.muted}>
                Sikka Wealth never holds client funds or securities. Equities &amp; ETFs reside in your own CDSL/NSDL Demat; Mutual Funds reside in your own RTA folios. DISTRIBUTOR (MFD Regular) and ADVISORY (RIA/RA Direct) mandates are strictly isolated.
              </Text>
            )}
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
