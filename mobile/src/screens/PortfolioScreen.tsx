import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import {
  type ClientNotificationItem,
  type FamilyXrayResponse,
  fetchFamilyXray,
  fetchMyNotifications,
  fetchOrderTimeline,
  initiateOtpPull,
  type OrderTimelineItem,
  verifyOtpPull,
} from '../services/wealthApi';
import { TOKENS } from '../theme/tokens';

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString('en-IN')}`;
}

export const PortfolioScreen: React.FC = () => {
  const {
    session,
    summary,
    summaryLoading,
    summaryError,
    reloadSummary,
    setActiveTab,
    openAccountSheet,
  } = useWealth();

  const [timeline, setTimeline] = useState<OrderTimelineItem[]>([]);
  const [notifications, setNotifications] = useState<ClientNotificationItem[]>([]);
  const [familyXray, setFamilyXray] = useState<FamilyXrayResponse | null>(null);

  const [otpProvider, setOtpProvider] = useState<'MF_CENTRAL' | 'SETU_AA'>('MF_CENTRAL');
  const [otpMobile, setOtpMobile] = useState('');
  const [otpPan, setOtpPan] = useState('');
  const [otpSessionId, setOtpSessionId] = useState<string | null>(null);
  const [otpCode, setOtpCode] = useState('');
  const [otpResult, setOtpResult] = useState<{ lotsCount: number; totalValue: number; drag: number } | null>(null);
  const [otpMsg, setOtpMsg] = useState<string | null>(null);
  const [otpErr, setOtpErr] = useState<string | null>(null);

  useEffect(() => {
    if (!session) {
      setTimeline([]);
      setNotifications([]);
      setFamilyXray(null);
      return;
    }
    fetchOrderTimeline().then(setTimeline).catch(() => null);
    fetchMyNotifications().then(setNotifications).catch(() => null);
    fetchFamilyXray().then(setFamilyXray).catch(() => null);
  }, [session, summary]);

  async function handleOtpInitiate() {
    setOtpErr(null);
    setOtpMsg(null);
    try {
      const res = await initiateOtpPull({
        mobile: otpMobile.trim(),
        pan: otpPan.trim().toUpperCase(),
        provider: otpProvider,
      });
      setOtpSessionId(res.session_id);
      setOtpMsg(`OTP sent via ${res.provider}. Enter 6-digit code to pull holdings.`);
    } catch (e: unknown) {
      setOtpErr(e instanceof Error ? e.message : 'Failed to initiate OTP pull');
    }
  }

  async function handleOtpVerify() {
    if (!otpSessionId) return;
    setOtpErr(null);
    setOtpMsg(null);
    try {
      const res = await verifyOtpPull({ session_id: otpSessionId, otp: otpCode.trim() });
      setOtpResult({
        lotsCount: res.lots.length,
        totalValue: Number(res.xray?.total_value_inr ?? 0),
        drag: Number(res.xray?.annual_commission_drag_inr ?? 0),
      });
      setOtpSessionId(null);
      setOtpCode('');
      setOtpMsg('Portfolio pulled & X-Ray computed.');
    } catch (e: unknown) {
      setOtpErr(e instanceof Error ? e.message : 'OTP verification failed');
    }
  }

  const otpPullCard = (
    <View style={styles.card}>
      <Text style={styles.cardTitle}>1-Minute OTP Portfolio Pull</Text>
      <Text style={styles.muted}>
        Pull Mutual Fund &amp; Demat holdings via MF Central or Setu Account Aggregator.
      </Text>
      <View style={styles.ctaRow}>
        {(['MF_CENTRAL', 'SETU_AA'] as const).map((p) => (
          <Pressable
            key={p}
            onPress={() => setOtpProvider(p)}
            style={[styles.secondaryBtn, otpProvider === p && styles.primaryBtn]}
          >
            <Text style={[styles.secondaryBtnText, otpProvider === p && styles.primaryBtnText]}>
              {p === 'MF_CENTRAL' ? 'MF Central' : 'Setu AA'}
            </Text>
          </Pressable>
        ))}
      </View>
      {otpMsg && <Text style={styles.okText}>{otpMsg}</Text>}
      {otpErr && <Text style={styles.errorText}>{otpErr}</Text>}
      {!otpSessionId ? (
        <>
          <TextInput value={otpMobile} onChangeText={setOtpMobile} placeholder="10-digit Indian Mobile" keyboardType="phone-pad" style={styles.input} />
          <TextInput value={otpPan} onChangeText={setOtpPan} placeholder="PAN (ABCDE1234F)" autoCapitalize="characters" style={styles.input} />
          <Pressable onPress={handleOtpInitiate} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Send OTP</Text>
          </Pressable>
        </>
      ) : (
        <>
          <TextInput value={otpCode} onChangeText={setOtpCode} placeholder="6-digit OTP" keyboardType="numeric" style={styles.input} />
          <Pressable onPress={handleOtpVerify} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Verify OTP &amp; Run X-Ray</Text>
          </Pressable>
        </>
      )}
      {otpResult && (
        <Text style={styles.muted}>
          Pulled {otpResult.lotsCount} lots · Value: {formatINR(otpResult.totalValue)} · Est. Regular TER Drag: {formatINR(otpResult.drag)}/yr
        </Text>
      )}
    </View>
  );

  if (!session) {
    return (
      <ScrollView style={styles.container} contentContainerStyle={styles.emptyWrap}>
        <Text style={styles.eyebrow}>PORTFOLIO &amp; HOLDINGS</Text>
        <Text style={styles.title}>Sign in to view your live portfolio</Text>
        <Text style={styles.muted}>
          Your holdings, target allocation drift, transition schedule, and execution orders are loaded directly from your encrypted Sikka Wealth account.
        </Text>
        <View style={styles.ctaRow}>
          <Pressable onPress={openAccountSheet} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Sign In</Text>
          </Pressable>
          <Pressable onPress={() => setActiveTab('build')} style={styles.secondaryBtn}>
            <Text style={styles.secondaryBtnText}>Run CAS X-Ray</Text>
          </Pressable>
        </View>
        {otpPullCard}
      </ScrollView>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.header}>
        <View>
          <Text style={styles.eyebrow}>PORTFOLIO · LIVE CUSTODY</Text>
          <Text style={styles.title}>{formatINR(summary?.total_value_inr ?? 0)}</Text>
        </View>
        <Pressable onPress={reloadSummary} style={styles.secondaryBtn}>
          <Text style={styles.secondaryBtnText}>Refresh</Text>
        </Pressable>
      </View>

      {summaryLoading && <ActivityIndicator size="small" color={TOKENS.colors.darkCard} />}

      {summaryError && (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{summaryError}</Text>
          <Pressable onPress={reloadSummary} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Retry</Text>
          </Pressable>
        </View>
      )}

      {!summaryLoading && summary && summary.holdings.length === 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>No holdings imported yet</Text>
          <Text style={styles.muted}>
            Upload your CAMS/KFintech/NSDL/CDSL CAS PDF to run a live X-Ray and generate your personalized basket.
          </Text>
          <View style={styles.ctaRow}>
            <Pressable onPress={() => setActiveTab('build')} style={styles.primaryBtn}>
              <Text style={styles.primaryBtnText}>Run CAS X-Ray</Text>
            </Pressable>
            <Pressable onPress={() => setActiveTab('home')} style={styles.secondaryBtn}>
              <Text style={styles.secondaryBtnText}>Explore 3 Baskets</Text>
            </Pressable>
          </View>
        </View>
      )}

      {summary && summary.holdings.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Holdings ({summary.holdings.length})</Text>
          {summary.holdings.map((h, idx) => (
            <View key={`${h.isin}-${idx}`} style={styles.row}>
              <View style={{ flex: 1 }}>
                <Text style={styles.rowTitle}>{h.symbol || h.name}</Text>
                <Text style={styles.muted}>
                  {h.isin} · {h.units} units · {h.plan_type}
                </Text>
              </View>
              <Text style={styles.rowValue}>{formatINR(h.current_value)}</Text>
            </View>
          ))}
        </View>
      )}

      {summary?.target_allocation && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>
            Active Target Allocation ({summary.target_allocation.suitability_status})
          </Text>
          <Text style={styles.muted}>
            Tracking Error: {summary.target_allocation.tracking_error_bps} bps
          </Text>
          {summary.target_allocation.target_weights.slice(0, 6).map((tw) => (
            <View key={tw.instrument_id} style={styles.row}>
              <Text style={styles.rowTitle}>{tw.symbol}</Text>
              <Text style={styles.rowValue}>{(tw.target_weight_bps / 100).toFixed(1)}%</Text>
            </View>
          ))}
        </View>
      )}

      {notifications.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Proactive Alerts ({notifications.length})</Text>
          {notifications.slice(0, 5).map((n) => (
            <View key={n.id} style={styles.row}>
              <View style={{ flex: 1 }}>
                <Text style={styles.rowTitle}>{n.title}</Text>
                <Text style={styles.muted}>{n.body}</Text>
              </View>
              <Text style={styles.statusTag}>{n.event_type}</Text>
            </View>
          ))}
        </View>
      )}

      {familyXray && familyXray.total_lots > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>
            Family Consolidated X-Ray ({familyXray.member_client_count} member{familyXray.member_client_count > 1 ? 's' : ''})
          </Text>
          <Text style={styles.muted}>
            {familyXray.total_lots} lots · Total: {formatINR(Number(familyXray.xray?.total_value_inr ?? 0))} · Annual TER Drag: {formatINR(Number(familyXray.xray?.annual_commission_drag_inr ?? 0))}
          </Text>
        </View>
      )}

      {timeline.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Order Execution Timeline ({timeline.length})</Text>
          {timeline.slice(0, 5).map((item) => (
            <View key={item.proposal_id} style={styles.row}>
              <View style={{ flex: 1 }}>
                <Text style={styles.rowTitle}>Proposal {item.proposal_id.slice(0, 12)}</Text>
                <Text style={styles.muted}>{item.orders.length} leg(s)</Text>
              </View>
              <Text style={styles.statusTag}>{item.stage}</Text>
            </View>
          ))}
        </View>
      )}

      {summary && summary.execution_orders.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Recent Orders ({summary.execution_orders.length})</Text>
          {summary.execution_orders.map((ord) => (
            <View key={ord.id} style={styles.row}>
              <View>
                <Text style={styles.rowTitle}>
                  {ord.side} · {ord.execution_rail}
                </Text>
                <Text style={styles.muted}>{ord.external_order_id || ord.id}</Text>
              </View>
              <Text style={styles.statusTag}>{ord.status}</Text>
            </View>
          ))}
        </View>
      )}

      {otpPullCard}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: TOKENS.colors.groupedFill },
  content: { padding: 20, paddingBottom: 110, gap: 16 },
  emptyWrap: { padding: 24, paddingTop: 64, gap: 14 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  eyebrow: { fontSize: 10, letterSpacing: 1.4, color: TOKENS.colors.textSecondary, fontWeight: '600' },
  title: { fontSize: 26, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  muted: { fontSize: 12, color: TOKENS.colors.textSecondary, lineHeight: 18 },
  ctaRow: { flexDirection: 'row', gap: 10, marginTop: 8 },
  primaryBtn: { backgroundColor: TOKENS.colors.darkCard, borderRadius: 999, paddingHorizontal: 18, paddingVertical: 10 },
  primaryBtnText: { color: '#DFF264', fontSize: 12, fontWeight: '700' },
  secondaryBtn: { backgroundColor: '#FFFFFF', borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)', borderRadius: 999, paddingHorizontal: 16, paddingVertical: 10 },
  secondaryBtnText: { color: TOKENS.colors.textPrimary, fontSize: 12, fontWeight: '600' },
  errorBox: { backgroundColor: '#FEF2F2', borderColor: '#FCA5A5', borderWidth: 1, borderRadius: 16, padding: 14, gap: 10 },
  errorText: { fontSize: 12, color: '#991B1B' },
  card: { backgroundColor: '#FFFFFF', borderRadius: 18, padding: 16, borderWidth: 1, borderColor: 'rgba(24,36,24,0.1)', gap: 10 },
  cardTitle: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: 'rgba(24,36,24,0.06)' },
  rowTitle: { fontSize: 13, fontWeight: '600', color: TOKENS.colors.textPrimary },
  rowValue: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  statusTag: { fontSize: 10, fontWeight: '700', color: '#065F46', backgroundColor: '#ECFDF5', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
  input: { backgroundColor: TOKENS.colors.groupedFill, borderRadius: 10, borderWidth: 1, borderColor: 'rgba(24,36,24,0.15)', paddingHorizontal: 12, paddingVertical: 9, fontSize: 13 },
  okText: { fontSize: 12, fontWeight: '600', color: '#065F46', backgroundColor: '#ECFDF5', padding: 10, borderRadius: 10 },
});
