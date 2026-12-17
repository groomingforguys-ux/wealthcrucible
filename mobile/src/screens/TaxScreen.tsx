import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useWealth } from '../context/WealthContext';
import { previewTaxHarvest } from '../services/wealthApi';
import { TOKENS } from '../theme/tokens';
import type { TaxHarvestResponse } from '../types';

function formatINR(value: number): string {
  return `₹${Math.round(value).toLocaleString('en-IN')}`;
}

export const TaxScreen: React.FC = () => {
  const { summary, uploadedLots, setActiveTab } = useWealth();
  const activeLots = summary?.holdings?.length ? summary.holdings : uploadedLots;
  const scheduledLegs = summary?.scheduled_transition_legs ?? [];

  const [harvest, setHarvest] = useState<TaxHarvestResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeLots.length) {
      setHarvest(null);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    previewTaxHarvest({ lots: activeLots, ltcg_used_ytd_inr: 0 })
      .then((res) => {
        if (active) setHarvest(res);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to compute tax harvest');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [activeLots]);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.eyebrow}>SEC 112A &amp; STAGED EXIT-LOAD ENGINE</Text>
      <Text style={styles.title}>Tax &amp; Staged Unlocks</Text>

      {loading && <ActivityIndicator size="small" color={TOKENS.colors.darkCard} />}
      {error && <Text style={styles.errorText}>{error}</Text>}

      {!loading && activeLots.length === 0 && scheduledLegs.length === 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>No tax lots loaded yet</Text>
          <Text style={styles.muted}>
            Upload your CAS PDF in the Build tab to compute your ₹1,25,000 Sec 112A tax-gain harvest and 365-day exit-load unlock calendar.
          </Text>
          <Pressable onPress={() => setActiveTab('build')} style={styles.primaryBtn}>
            <Text style={styles.primaryBtnText}>Upload CAS PDF →</Text>
          </Pressable>
        </View>
      )}

      {harvest && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Q4 Sec 112A Tax-Gain Harvest</Text>
          <Text style={styles.muted}>
            Harvestable LTCG (0% tax): {formatINR(harvest.harvestable_ltcg_gain_inr)} · Est. Tax Saved: {formatINR(harvest.estimated_tax_saved_inr)}
          </Text>
          <Text style={styles.muted}>
            Loss Offset Available: {formatINR(harvest.loss_offset_available_inr)}
          </Text>
          {harvest.candidates.map((c, idx) => (
            <View key={`${c.isin}-${idx}`} style={styles.row}>
              <View style={{ flex: 1 }}>
                <Text style={styles.rowTitle}>{c.name}</Text>
                <Text style={styles.muted}>{c.gain_type} · {c.holding_days}d · {c.action}</Text>
              </View>
              <Text style={styles.rowValue}>{formatINR(c.estimated_gain_or_loss_inr)}</Text>
            </View>
          ))}
        </View>
      )}

      {scheduledLegs.length > 0 && (
        <View style={styles.card}>
          <Text style={styles.cardTitle}>Staged Transition Unlocks ({scheduledLegs.length})</Text>
          {scheduledLegs.map((leg) => (
            <View key={leg.id} style={styles.row}>
              <View style={{ flex: 1 }}>
                <Text style={styles.rowTitle}>{leg.isin} · {leg.action}</Text>
                <Text style={styles.muted}>Unlock: {leg.scheduled_date} · {leg.reason}</Text>
              </View>
              <Text style={styles.statusTag}>{leg.status}</Text>
            </View>
          ))}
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
  errorText: { fontSize: 12, color: '#991B1B' },
  card: { backgroundColor: '#FFFFFF', borderRadius: 18, padding: 16, borderWidth: 1, borderColor: 'rgba(24,36,24,0.1)', gap: 10 },
  cardTitle: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  muted: { fontSize: 12, color: TOKENS.colors.textSecondary, lineHeight: 18 },
  primaryBtn: { alignSelf: 'flex-start', backgroundColor: TOKENS.colors.darkCard, borderRadius: 999, paddingHorizontal: 16, paddingVertical: 10 },
  primaryBtnText: { color: '#DFF264', fontSize: 12, fontWeight: '700' },
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: 'rgba(24,36,24,0.06)' },
  rowTitle: { fontSize: 13, fontWeight: '600', color: TOKENS.colors.textPrimary },
  rowValue: { fontSize: 13, fontWeight: '700', color: TOKENS.colors.textPrimary, fontVariant: ['tabular-nums'] },
  statusTag: { fontSize: 10, fontWeight: '700', color: '#065F46', backgroundColor: '#ECFDF5', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
});
