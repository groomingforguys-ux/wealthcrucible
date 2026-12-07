import React, { useState } from 'react';
import {
  Modal,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import {
  IconCheck,
  IconClose,
  MoneyText,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS } from '../theme/tokens';
import { triggerImpactHaptic, triggerSuccessHaptic } from '../utils/haptics';

export const ImportCasSheet: React.FC = () => {
  const {
    importCasOpen,
    closeImportCas,
    outsideAssets,
    outsideNetWorthINR,
    netWorthINR,
    importCasHoldings,
  } = useWealth();

  const [pan, setPan] = useState('ABCDE1234F');
  const [dob, setDob] = useState('15081994');
  const [importedBanner, setImportedBanner] = useState(false);

  const handleImport = () => {
    triggerImpactHaptic('medium');
    importCasHoldings(pan, dob);
    triggerSuccessHaptic();
    setImportedBanner(true);
  };

  return (
    <Modal
      visible={importCasOpen}
      animationType="slide"
      presentationStyle="pageSheet"
      onRequestClose={closeImportCas}
    >
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>EXTERNAL HOLDINGS · VOUCH-STYLE SYNC</Text>
            <Text style={styles.title}>Import CAS &amp; Outside Accounts</Text>
          </View>
          <Pressable onPress={closeImportCas} style={styles.closeBtn}>
            <IconClose size={18} color={TOKENS.colors.textPrimary} />
          </Pressable>
        </View>

        <ScrollView contentContainerStyle={styles.scroll}>
          {/* Invesol-style Whole Money Net Worth */}
          <SurfaceCard variant="elevated" padding={16} style={styles.netWorthCard}>
            <Text style={styles.cardLabel}>COMBINED NET WORTH (SIKKA + OUTSIDE)</Text>
            <MoneyText amount={netWorthINR + outsideNetWorthINR} style={styles.netWorthAmount} />
            <View style={styles.splitRow}>
              <Text style={styles.splitText}>
                Sikka Demat: <MoneyText amount={netWorthINR} style={styles.splitBold} />
              </Text>
              <Text style={styles.splitText}>
                Outside: <MoneyText amount={outsideNetWorthINR} style={styles.splitBold} />
              </Text>
            </View>
          </SurfaceCard>

          {/* CAS PDF Unlock Form */}
          <SurfaceCard padding={16} style={styles.formCard}>
            <Text style={styles.sectionTitle}>Upload CDSL / NSDL CAS Statement</Text>
            <Text style={styles.helperText}>
              Protected PDFs require your PAN and Date of Birth (DDMMYYYY) to parse lots locally.
            </Text>

            <Text style={styles.inputLabel}>PAN</Text>
            <TextInput
              value={pan}
              onChangeText={(t) => setPan(t.toUpperCase())}
              autoCapitalize="characters"
              maxLength={10}
              placeholder="ABCDE1234F"
              style={[styles.input, TABULAR_NUMS]}
            />

            <Text style={styles.inputLabel}>Date of Birth (DDMMYYYY)</Text>
            <TextInput
              value={dob}
              onChangeText={(t) => setDob(t.replace(/\D/g, '').slice(0, 8))}
              keyboardType="number-pad"
              maxLength={8}
              placeholder="15081994"
              style={[styles.input, TABULAR_NUMS]}
            />

            <Pressable onPress={handleImport} style={styles.primaryBtn}>
              <Text style={styles.primaryBtnText}>Parse &amp; Sync CAS Statement</Text>
            </Pressable>

            {importedBanner && (
              <View style={styles.successBanner}>
                <IconCheck size={16} color={TOKENS.colors.emerald} />
                <Text style={styles.successText}>
                  CAS synced! Outside holdings updated with live freshness timestamps.
                </Text>
              </View>
            )}
          </SurfaceCard>

          {/* Synced Outside Accounts with Source & Freshness */}
          <Text style={styles.listHeading}>LINKED OUTSIDE ACCOUNTS</Text>
          {outsideAssets.map((row) => (
            <SurfaceCard key={row.id} padding={14} style={styles.accountRow}>
              <View style={styles.accountTop}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.accountTitle}>{row.label}</Text>
                  <Text style={styles.accountSub}>
                    {row.assetClass} · {row.countLabel}
                  </Text>
                </View>
                <MoneyText amount={row.valueINR} style={styles.accountVal} />
              </View>
              <View style={styles.badgeRow}>
                <StatusPill label={row.source} tone="neutral" />
                <StatusPill label={row.syncedLabel} tone="emerald" />
              </View>
            </SurfaceCard>
          ))}
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: TOKENS.colors.canvas },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingTop: 14,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  eyebrow: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 10,
    letterSpacing: 1.0,
    color: TOKENS.colors.textSecondary,
  },
  title: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 20,
    color: TOKENS.colors.textPrimary,
    marginTop: 2,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  scroll: { padding: 20, paddingBottom: 40, gap: 14 },
  netWorthCard: { backgroundColor: TOKENS.colors.darkCard, gap: 6 },
  cardLabel: {
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.9,
    color: TOKENS.colors.textInverseMuted,
  },
  netWorthAmount: {
    fontSize: 28,
    fontWeight: '700',
    color: TOKENS.colors.chartreuse,
  },
  splitRow: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 4 },
  splitText: { fontSize: 12, color: TOKENS.colors.textInverseMuted },
  splitBold: { fontSize: 12, fontWeight: '700', color: TOKENS.colors.textInverse },
  formCard: { gap: 8 },
  sectionTitle: { fontSize: 16, fontWeight: '700', color: TOKENS.colors.textPrimary },
  helperText: { fontSize: 12, lineHeight: 17, color: TOKENS.colors.textSecondary },
  inputLabel: { fontSize: 11, fontWeight: '700', color: TOKENS.colors.textSecondary, marginTop: 6 },
  input: {
    height: 44,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    paddingHorizontal: 12,
    fontSize: 14,
    color: TOKENS.colors.textPrimary,
    backgroundColor: TOKENS.colors.canvas,
  },
  primaryBtn: {
    marginTop: 8,
    minHeight: 46,
    borderRadius: 12,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryBtnText: { fontSize: 14, fontWeight: '700', color: TOKENS.colors.textInverse },
  successBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    padding: 10,
    borderRadius: 10,
    backgroundColor: TOKENS.colors.emeraldSoft,
    marginTop: 4,
  },
  successText: { flex: 1, fontSize: 12, fontWeight: '600', color: TOKENS.colors.emerald },
  listHeading: {
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.9,
    color: TOKENS.colors.textSecondary,
    marginTop: 6,
  },
  accountRow: { gap: 8 },
  accountTop: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 10 },
  accountTitle: { fontSize: 14, fontWeight: '700', color: TOKENS.colors.textPrimary },
  accountSub: { fontSize: 12, color: TOKENS.colors.textSecondary, marginTop: 2 },
  accountVal: { fontSize: 15, fontWeight: '700', color: TOKENS.colors.textPrimary },
  badgeRow: { flexDirection: 'row', gap: 8 },
});
