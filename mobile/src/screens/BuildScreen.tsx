import * as DocumentPicker from 'expo-document-picker';
import React, { useState } from 'react';
import {
  ActivityIndicator,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import {
  computeDynamicSip,
  executeProposal,
  generateTransitionPlan,
  proposeWithConsent,
  runPortfolioXRay,
  solvePersonalizedTarget,
  submitRiskProfile,
  uploadCasPdf,
} from '../services/wealthApi';
import { TOKENS } from '../theme/tokens';
import type {
  ClientRegulatoryMode,
  ExternalHoldingLot,
  HouseholdContext,
  RiskProfileResponse,
  SimulationLeg,
  SolveTargetResponse,
  TransitionPlanResponse,
  XRayResponse,
} from '../types';

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString('en-IN')}`;
}

export const BuildScreen: React.FC = () => {
  const { session, openAccountSheet, uploadedLots, setUploadedLots, reloadSummary } = useWealth();

  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Step 1: CAS Upload & X-Ray
  const [casPassword, setCasPassword] = useState('');
  const [csvText, setCsvText] = useState('');
  const [xray, setXray] = useState<XRayResponse | null>(null);

  // Step 2: Risk & Household
  const [regulatoryMode, setRegulatoryMode] = useState<ClientRegulatoryMode>('ADVISORY');
  const [horizonYears, setHorizonYears] = useState('8');
  const [drawdownTol, setDrawdownTol] = useState('20');
  const [realEstateInr, setRealEstateInr] = useState('0');
  const [sgbInr, setSgbInr] = useState('0');
  const [esopInr, setEsopInr] = useState('0');
  const [riskResult, setRiskResult] = useState<RiskProfileResponse | null>(null);

  // Step 3: Overlay Solver
  const [basketSlug, setBasketSlug] = useState('multi-asset-balanced');
  const [capitalInr, setCapitalInr] = useState('500000');
  const [sipInr, setSipInr] = useState('25000');
  const [excludeInfy, setExcludeInfy] = useState(true);
  const [solved, setSolved] = useState<SolveTargetResponse | null>(null);
  const [sipLegs, setSipLegs] = useState<SimulationLeg[]>([]);

  // Step 4: Transition & Execution
  const [transition, setTransition] = useState<TransitionPlanResponse | null>(null);
  const [mitcAccepted, setMitcAccepted] = useState(false);
  const [consentSigned, setConsentSigned] = useState(false);
  const [receipt, setReceipt] = useState<string | null>(null);

  const household: HouseholdContext = {
    physical_real_estate_inr: Number(realEstateInr) || 0,
    employer_tickers: excludeInfy ? ['INFY'] : [],
    employer_stock_inr: Number(esopInr) || 0,
    existing_sgb_gold_inr: Number(sgbInr) || 0,
    liquid_cash_fd_inr: 0,
  };

  async function handlePickCasNative() {
    setErrorMsg(null);
    const res = await DocumentPicker.getDocumentAsync({
      type: 'application/pdf',
      copyToCacheDirectory: true,
    });
    if (res.canceled || !res.assets?.[0]) return;
    const asset = res.assets[0];
    setBusy(true);
    try {
      const parsed = await uploadCasPdf(
        (asset.file as File | undefined) ?? { uri: asset.uri, name: asset.name, type: 'application/pdf' },
        casPassword,
        basketSlug
      );
      setUploadedLots(parsed.lots);
      setXray(parsed.xray);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'CAS PDF parse failed');
    } finally {
      setBusy(false);
    }
  }

  async function handleRunCsvXRay() {
    if (!csvText.trim()) {
      setErrorMsg('Paste CSV rows (isin,name,asset_class,plan_type,units,current_price,current_value) or upload a CAS PDF.');
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await runPortfolioXRay({ lots: uploadedLots, csv_text: csvText, household });
      setXray(res);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'X-Ray failed');
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmitRisk() {
    if (!session) {
      openAccountSheet();
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await submitRiskProfile({
        external_user_id: session.email || 'mobile-user',
        full_name: session.email.split('@')[0] || 'Sikka Investor',
        pan: 'ABCDE1234F',
        regulatory_mode: regulatoryMode,
        household,
        answers: {
          horizon_years: Math.max(1, Number(horizonYears) || 8),
          max_drawdown_tolerance_pct: Math.max(5, Number(drawdownTol) || 20),
          liquidity_need_12m_pct: 10,
          income_stability: 'HIGH',
          leverage_or_emi_pct: 15,
          equity_experience_years: 4,
        },
      });
      setRiskResult(res);
      if (regulatoryMode === 'DISTRIBUTOR') {
        setBasketSlug('mf-wealth-core');
      } else if (basketSlug === 'mf-wealth-core') {
        setBasketSlug('mf-wealth-core-direct');
      }
      setStep(3);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Risk profile failed');
    } finally {
      setBusy(false);
    }
  }

  async function handleSolveOverlay() {
    setBusy(true);
    setErrorMsg(null);
    try {
      const res = await solvePersonalizedTarget({
        client_id: riskResult?.client_id,
        basket_slug: basketSlug,
        regulatory_mode: regulatoryMode,
        risk_score: riskResult?.risk_score ?? 65,
        risk_tier: riskResult?.risk_tier ?? 'BALANCED',
        household,
        constraints: {
          capital_inr: Math.max(5000, Number(capitalInr) || 100000),
          monthly_sip_inr: Math.max(0, Number(sipInr) || 0),
          excluded_isins: excludeInfy ? ['INFY'] : [],
          excluded_sectors: [],
          do_not_sell_isins: [],
          max_single_weight_bps: 1200,
          annual_ltcg_tax_budget_inr: 125000,
        },
      });
      setSolved(res);
      if (Number(sipInr) > 0) {
        const sipRes = await computeDynamicSip({
          basket_slug: basketSlug,
          monthly_sip_inr: Number(sipInr),
          current_holdings_inr: {},
        });
        setSipLegs(sipRes.legs);
      }
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Target solve failed');
    } finally {
      setBusy(false);
    }
  }

  async function handleGenerateTransition() {
    if (!solved) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const lots: ExternalHoldingLot[] = uploadedLots;
      const tp = await generateTransitionPlan({
        client_id: riskResult?.client_id ?? 'preview-client',
        target_allocation_id: solved.target_allocation_id,
        legacy_lots: lots,
        target_weights: solved.target_weights,
        do_not_sell_isins: [],
        annual_ltcg_tax_budget_inr: 125000,
      });
      setTransition(tp);
      setStep(4);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Transition planner failed');
    } finally {
      setBusy(false);
    }
  }

  async function handleProposeAndExecute() {
    if (!session) {
      openAccountSheet();
      return;
    }
    if (!solved) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const prop = await proposeWithConsent({
        client_id: riskResult?.client_id ?? session.email,
        basket_slug: basketSlug,
        regulatory_mode: regulatoryMode,
        kyc_verified: true,
        mitc_accepted: mitcAccepted,
        agreement_signed: consentSigned,
        legs: solved.order_plan.legs,
        target_weights: Object.fromEntries(
          solved.target_weights.map((w) => [w.instrument_id, w.target_weight_bps / 10000])
        ),
      });
      const exec = await executeProposal({ proposal_id: prop.proposal_id });
      setReceipt(
        `Proposal ${exec.proposal_id} · Mode: ${exec.execution_mode} (DRY_RUN=${String(exec.dry_run)}) · ${exec.orders.length} orders queued`
      );
      await reloadSummary();
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : 'Execution failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.eyebrow}>PERSONALIZED RIA ENGINE · 4-STEP STUDIO</Text>
      <Text style={styles.title}>Build Your Portfolio</Text>

      <View style={styles.stepRow}>
        {([1, 2, 3, 4] as const).map((s) => (
          <Pressable
            key={s}
            onPress={() => setStep(s)}
            style={[styles.stepPill, step === s && styles.stepPillActive]}
          >
            <Text style={[styles.stepText, step === s && styles.stepTextActive]}>Step {s}</Text>
          </Pressable>
        ))}
      </View>

      {busy && <ActivityIndicator size="small" color={TOKENS.colors.darkCard} />}
      {errorMsg && (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{errorMsg}</Text>
        </View>
      )}

      {step === 1 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>1. CAS PDF X-Ray (CAMS / KFintech / NSDL / CDSL)</Text>
          <Text style={styles.muted}>
            Parsed strictly in-memory on the backend. Passwords &amp; PDFs are never saved or logged.
          </Text>
          <TextInput
            secureTextEntry
            value={casPassword}
            onChangeText={setCasPassword}
            placeholder="CAS PAN / Password"
            style={styles.input}
          />
          {Platform.OS === 'web' ? (
            <View style={styles.webUploadWrap}>
              <input
                type="file"
                accept="application/pdf"
                onChange={async (e: React.ChangeEvent<HTMLInputElement>) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  setBusy(true);
                  setErrorMsg(null);
                  try {
                    const parsed = await uploadCasPdf(file, casPassword, basketSlug);
                    setUploadedLots(parsed.lots);
                    setXray(parsed.xray);
                  } catch (err: unknown) {
                    setErrorMsg(err instanceof Error ? err.message : 'CAS PDF parse failed');
                  } finally {
                    setBusy(false);
                  }
                }}
              />
            </View>
          ) : (
            <Pressable onPress={handlePickCasNative} style={styles.primaryBtn}>
              <Text style={styles.primaryBtnText}>Select CAS PDF</Text>
            </Pressable>
          )}

          <Text style={styles.muted}>Or paste CSV rows:</Text>
          <TextInput
            multiline
            numberOfLines={3}
            value={csvText}
            onChangeText={setCsvText}
            placeholder="isin,name,asset_class,plan_type,units,current_price,current_value"
            style={[styles.input, { minHeight: 72 }]}
          />
          <View style={styles.rowBtns}>
            <Pressable onPress={handleRunCsvXRay} style={styles.secondaryBtn}>
              <Text style={styles.secondaryBtnText}>Analyze CSV</Text>
            </Pressable>
            <Pressable onPress={() => setStep(2)} style={styles.primaryBtn}>
              <Text style={styles.primaryBtnText}>Next: Risk &amp; IPS →</Text>
            </Pressable>
          </View>

          {xray && (
            <View style={styles.resultBox}>
              <Text style={styles.rowTitle}>Imported Value: {formatINR(xray.total_value_inr)}</Text>
              <Text style={styles.muted}>
                Annual TER Drag: {formatINR(xray.annual_commission_drag_inr)}/yr · 5Y Drag: {formatINR(xray.five_year_compounded_drag_inr)}
              </Text>
              {xray.overlap_alerts.map((a, i) => (
                <Text key={i} style={styles.muted}>• {a}</Text>
              ))}
            </View>
          )}
        </View>
      )}

      {step === 2 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>2. Risk Profile, Household Context &amp; SEBI Mode</Text>
          <View style={styles.rowBtns}>
            {(['ADVISORY', 'DISTRIBUTOR'] as ClientRegulatoryMode[]).map((m) => (
              <Pressable
                key={m}
                onPress={() => setRegulatoryMode(m)}
                style={[styles.stepPill, regulatoryMode === m && styles.stepPillActive]}
              >
                <Text style={[styles.stepText, regulatoryMode === m && styles.stepTextActive]}>{m}</Text>
              </Pressable>
            ))}
          </View>
          <TextInput keyboardType="numeric" value={horizonYears} onChangeText={setHorizonYears} placeholder="Goal Horizon (Years)" style={styles.input} />
          <TextInput keyboardType="numeric" value={drawdownTol} onChangeText={setDrawdownTol} placeholder="Max Drawdown Tolerance (%)" style={styles.input} />
          <TextInput keyboardType="numeric" value={realEstateInr} onChangeText={setRealEstateInr} placeholder="Physical Real Estate (INR)" style={styles.input} />
          <TextInput keyboardType="numeric" value={sgbInr} onChangeText={setSgbInr} placeholder="Existing SGB / Gold (INR)" style={styles.input} />
          <TextInput keyboardType="numeric" value={esopInr} onChangeText={setEsopInr} placeholder="Employer ESOP Stock (INR)" style={styles.input} />

          <Pressable onPress={handleSubmitRisk} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>
              {session ? 'Save Risk Profile & Generate IPS →' : 'Sign In to Save Risk & IPS'}
            </Text>
          </Pressable>
        </View>
      )}

      {step === 3 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>3. Constraint Overlay &amp; Live Target Solver</Text>
          <View style={styles.rowBtns}>
            {(regulatoryMode === 'ADVISORY'
              ? ['equity-core', 'multi-asset-balanced', 'mf-wealth-core-direct']
              : ['mf-wealth-core']
            ).map((slug) => (
              <Pressable
                key={slug}
                onPress={() => setBasketSlug(slug)}
                style={[styles.stepPill, basketSlug === slug && styles.stepPillActive]}
              >
                <Text style={[styles.stepText, basketSlug === slug && styles.stepTextActive]}>{slug}</Text>
              </Pressable>
            ))}
          </View>
          <TextInput keyboardType="numeric" value={capitalInr} onChangeText={setCapitalInr} placeholder="Capital (INR)" style={styles.input} />
          <TextInput keyboardType="numeric" value={sipInr} onChangeText={setSipInr} placeholder="Monthly SIP (INR)" style={styles.input} />
          <Pressable onPress={() => setExcludeInfy((v) => !v)} style={styles.secondaryBtn}>
            <Text style={styles.secondaryBtnText}>
              {excludeInfy ? '✓ Excluding Employer Stock (INFY)' : 'Include INFY'}
            </Text>
          </Pressable>
          <Pressable onPress={handleSolveOverlay} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Solve Personalized Target</Text>
          </Pressable>

          {solved && (
            <View style={styles.resultBox}>
              <Text style={styles.rowTitle}>
                {solved.suitability_status} · Tracking Error {solved.tracking_error_bps} bps
              </Text>
              <Text style={styles.muted}>
                Deployed {formatINR(solved.order_plan.deployed_amount_inr)} · Buffer {formatINR(solved.order_plan.cash_buffer_inr)}
              </Text>
              {sipLegs.length > 0 && (
                <Text style={styles.muted}>Dynamic SIP split: {sipLegs.length} underweight legs</Text>
              )}
              <Pressable onPress={handleGenerateTransition} style={styles.primaryBtn}>
                <Text style={styles.primaryBtnText}>Next: Transition &amp; Execute →</Text>
              </Pressable>
            </View>
          )}
        </View>
      )}

      {step === 4 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>4. Tax-Aware Transition &amp; Dry-Run Execution</Text>
          {transition && (
            <View style={styles.resultBox}>
              <Text style={styles.rowTitle}>
                Tax Saved: {formatINR(transition.tax_saved_vs_immediate_inr)} · Exit Load Saved: {formatINR(transition.exit_load_saved_inr)}
              </Text>
              <Text style={styles.muted}>{transition.legs.length} phased transition legs computed.</Text>
            </View>
          )}

          <Text style={styles.badge}>
            {basketSlug.startsWith('mf-') ? 'BSE StAR MF v2.0 / MfAPIs' : 'DhanHQ v2 / Zerodha Kite'} · DRY RUN
          </Text>

          <Pressable onPress={() => setMitcAccepted((v) => !v)} style={styles.secondaryBtn}>
            <Text style={styles.secondaryBtnText}>
              {mitcAccepted ? '✓ SEBI MITC Accepted' : 'Accept SEBI MITC'}
            </Text>
          </Pressable>
          <Pressable onPress={() => setConsentSigned((v) => !v)} style={styles.secondaryBtn}>
            <Text style={styles.secondaryBtnText}>
              {consentSigned ? '✓ Client Consent Signed' : 'Sign Client Consent'}
            </Text>
          </Pressable>

          <Pressable
            disabled={!mitcAccepted || !consentSigned}
            onPress={handleProposeAndExecute}
            style={[styles.primaryBtn, (!mitcAccepted || !consentSigned) && { opacity: 0.5 }]}
          >
            <Text style={styles.primaryBtnText}>
              {session ? 'Dispatch Dry-Run Order Batch' : 'Sign In to Execute'}
            </Text>
          </Pressable>

          {receipt && (
            <View style={styles.resultBox}>
              <Text style={styles.rowTitle}>{receipt}</Text>
            </View>
          )}
        </View>
      )}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: TOKENS.colors.groupedFill },
  content: { padding: 20, paddingBottom: 110, gap: 14 },
  eyebrow: { fontSize: 10, letterSpacing: 1.4, color: TOKENS.colors.textSecondary, fontWeight: '600' },
  title: { fontSize: 24, fontWeight: '700', color: TOKENS.colors.textPrimary },
  stepRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  stepPill: { paddingHorizontal: 14, paddingVertical: 8, borderRadius: 999, backgroundColor: '#FFFFFF', borderWidth: 1, borderColor: 'rgba(24,36,24,0.14)' },
  stepPillActive: { backgroundColor: TOKENS.colors.darkCard, borderColor: TOKENS.colors.darkCard },
  stepText: { fontSize: 12, fontWeight: '600', color: TOKENS.colors.textPrimary },
  stepTextActive: { color: '#DFF264' },
  errorBox: { backgroundColor: '#FEF2F2', borderColor: '#FCA5A5', borderWidth: 1, borderRadius: 14, padding: 12 },
  errorText: { fontSize: 12, color: '#991B1B' },
  card: { backgroundColor: '#FFFFFF', borderRadius: 18, padding: 16, borderWidth: 1, borderColor: 'rgba(24,36,24,0.1)', gap: 12 },
  cardTitle: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  muted: { fontSize: 12, color: TOKENS.colors.textSecondary, lineHeight: 18 },
  input: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 10, borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)', paddingHorizontal: 12, paddingVertical: 10, fontSize: 13 },
  webUploadWrap: { padding: 8, backgroundColor: TOKENS.colors.groupedFill, borderRadius: 10 },
  rowBtns: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  primaryBtn: { backgroundColor: TOKENS.colors.darkCard, borderRadius: 999, paddingHorizontal: 16, paddingVertical: 11, alignItems: 'center' },
  primaryBtnText: { color: '#DFF264', fontSize: 12, fontWeight: '700' },
  secondaryBtn: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 999, paddingHorizontal: 14, paddingVertical: 10, alignItems: 'center' },
  secondaryBtnText: { color: TOKENS.colors.textPrimary, fontSize: 12, fontWeight: '600' },
  resultBox: { backgroundColor: '#F5FCEB', borderRadius: 12, padding: 12, gap: 6 },
  rowTitle: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary },
  badge: { alignSelf: 'flex-start', fontSize: 11, fontWeight: '700', color: '#065F46', backgroundColor: '#ECFDF5', paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999 },
});
