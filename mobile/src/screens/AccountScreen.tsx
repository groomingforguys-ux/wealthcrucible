import React, { useState } from 'react';
import { Alert, Linking, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { GhostButton } from '../components/Buttons';
import { IconCheck, IconDoc, IconLock } from '../components/Icons';
import { PressScale } from '../components/PressScale';
import { ScreenIntro } from '../components/ScreenIntro';
import { MOCK_NOMINEE, MOCK_STATEMENTS } from '../data/mockData';
import { CARD, COLORS, FONTS, PILL_BTN, RADIUS, SPACING, TYPE } from '../theme';

interface AccountScreenProps {
  hideByDefault: boolean;
  onHideByDefaultChange: (value: boolean) => void;
}

export const AccountScreen: React.FC<AccountScreenProps> = ({ hideByDefault, onHideByDefaultChange }) => {
  const [biometric, setBiometric] = useState(true);
  const [notifyRebalance, setNotifyRebalance] = useState(true);
  const [notifyTax, setNotifyTax] = useState(false);
  const [notifyToken, setNotifyToken] = useState(false);
  const [nomineeName, setNomineeName] = useState(MOCK_NOMINEE.name);
  const [nomineeRelation, setNomineeRelation] = useState(MOCK_NOMINEE.relation);

  const brokers = [
    { name: 'Zerodha Kite', id: 'kite', connected: true, accountNo: 'XA7***', expiry: 'Today, 11:59 PM' },
    { name: 'DhanHQ', id: 'dhan', connected: false },
    { name: 'Angel One SmartAPI', id: 'angel', connected: false },
  ];

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
      <ScreenIntro
        eyebrow="Custody & account"
        title="Your Demat, your control"
        sub="Sikka Wealth never takes custody. Brokers, biometrics, statements, and SEBI records live here."
      />

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Privacy</Text>
        <View style={styles.toggleRow}>
          <View style={styles.toggleCopy}>
            <Text style={styles.toggleTitle}>Hide balances by default</Text>
            <Text style={styles.toggleSub}>Mask rupee amounts when the app opens.</Text>
          </View>
          <Switch
            value={hideByDefault}
            onValueChange={onHideByDefaultChange}
            trackColor={{ false: COLORS.sageBorder, true: COLORS.emerald }}
            thumbColor={COLORS.inverse}
          />
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Notifications</Text>
        <ToggleRow
          title="Rebalance ready"
          sub="Only when projected alpha beats STT and fees."
          value={notifyRebalance}
          onValueChange={setNotifyRebalance}
        />
        <View style={styles.divider} />
        <ToggleRow
          title="Tax window"
          sub="March cost-basis reset reminder."
          value={notifyTax}
          onValueChange={setNotifyTax}
        />
        <View style={styles.divider} />
        <ToggleRow
          title="Broker token expiring"
          sub="Zerodha / Dhan session about to lapse."
          value={notifyToken}
          onValueChange={setNotifyToken}
        />
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Connected brokers</Text>
        <Text style={styles.sectionSub}>SEBI depository OAuth 2FA</Text>
        {brokers.map((broker) => (
          <View key={broker.id} style={styles.brokerRow}>
            <View style={{ flex: 1, paddingRight: 10 }}>
              <Text style={styles.brokerName}>{broker.name}</Text>
              <View style={styles.statusRow}>
                <View style={[styles.dot, !broker.connected && styles.dotIdle]} />
                <Text style={[styles.brokerStatus, !broker.connected && styles.idle]}>
                  {broker.connected ? 'Connected' : 'Available to link'}
                </Text>
              </View>
              {broker.connected && (
                <Text style={styles.mono}>
                  Client ID {broker.accountNo} · token {broker.expiry}
                </Text>
              )}
            </View>
            <PressScale
              style={[styles.smallBtn, !broker.connected && styles.linkBtn]}
              onPress={() => Alert.alert('Broker OAuth', `Direct API authentication with ${broker.name}.`)}
            >
              <Text style={[styles.smallBtnText, !broker.connected && styles.linkBtnText]}>
                {broker.connected ? 'Refresh' : 'Link'}
              </Text>
            </PressScale>
          </View>
        ))}
        <View style={[styles.toggleRow, { marginTop: 8, paddingTop: 12, borderTopWidth: 1, borderTopColor: COLORS.line }]}>
          <View style={styles.toggleCopy}>
            <Text style={styles.toggleTitle}>1-tap biometric execution</Text>
            <Text style={styles.toggleSub}>Face ID / fingerprint on every basket order.</Text>
          </View>
          <Switch
            value={biometric}
            onValueChange={setBiometric}
            trackColor={{ false: COLORS.sageBorder, true: COLORS.emerald }}
            thumbColor={COLORS.inverse}
          />
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Nominee</Text>
        <Text style={styles.fieldLabel}>Name</Text>
        <TextInput style={styles.input} value={nomineeName} onChangeText={setNomineeName} />
        <Text style={styles.fieldLabel}>Relation</Text>
        <TextInput style={styles.input} value={nomineeRelation} onChangeText={setNomineeRelation} />
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Statements</Text>
        {MOCK_STATEMENTS.map((doc, i) => (
          <View key={doc.id}>
            <View style={styles.docRow}>
              <IconDoc size={16} color={COLORS.goldDark} />
              <View style={{ flex: 1 }}>
                <Text style={styles.docTitle}>{doc.title}</Text>
                <Text style={styles.docSub}>
                  {doc.kind} · {doc.period}
                </Text>
              </View>
              <PressScale
                onPress={() => Alert.alert('Export', `${doc.title} will be emailed as a PDF.`)}
                style={styles.docHit}
              >
                <Text style={styles.link}>Export</Text>
              </PressScale>
            </View>
            {i !== MOCK_STATEMENTS.length - 1 && <View style={styles.divider} />}
          </View>
        ))}
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>SEBI regulatory vault</Text>
        <View style={styles.docRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.docTitle}>Investment advisory agreement</Text>
            <Text style={styles.docSub}>Aadhaar eSign · INA000018921</Text>
          </View>
          <PressScale onPress={() => Alert.alert('Signed agreement', 'Opening stamped PDF.')} style={styles.docHit}>
            <Text style={styles.link}>View</Text>
          </PressScale>
        </View>
        <View style={styles.divider} />
        <View style={styles.docRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.docTitle}>Central KYC</Text>
            <Text style={styles.docSub}>NDML KIN 9021***890</Text>
          </View>
          <View style={styles.verified}>
            <IconCheck size={10} color={COLORS.emerald} />
            <Text style={styles.verifiedText}>Verified</Text>
          </View>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.sectionTitle}>Grievance</Text>
        <PressScale
          style={styles.grievance}
          onPress={() => Linking.openURL('https://scores.sebi.gov.in')}
        >
          <Text style={styles.docTitle}>SEBI SCORES 2.0</Text>
          <Text style={styles.link}>Open</Text>
        </PressScale>
        <View style={styles.divider} />
        <PressScale style={styles.grievance} onPress={() => Linking.openURL('https://smartodr.in')}>
          <Text style={styles.docTitle}>SMART ODR</Text>
          <Text style={styles.link}>Open</Text>
        </PressScale>
      </View>

      <GhostButton
        label="Sign out"
        showArrow={false}
        onPress={() => Alert.alert('Sign out', 'You will need to authenticate again to view this Demat.')}
      />

      <View style={styles.trustFooter}>
        <IconLock size={12} color={COLORS.gold} />
        <Text style={styles.trustText}>Sikka Wealth Advisors Private Limited · SEBI Registered Research Analyst</Text>
      </View>
    </ScrollView>
  );
};

const ToggleRow = ({
  title,
  sub,
  value,
  onValueChange,
}: {
  title: string;
  sub: string;
  value: boolean;
  onValueChange: (v: boolean) => void;
}) => (
  <View style={styles.toggleRow}>
    <View style={styles.toggleCopy}>
      <Text style={styles.toggleTitle}>{title}</Text>
      <Text style={styles.toggleSub}>{sub}</Text>
    </View>
    <Switch
      value={value}
      onValueChange={onValueChange}
      trackColor={{ false: COLORS.sageBorder, true: COLORS.emerald }}
      thumbColor={COLORS.inverse}
    />
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.cream },
  content: { padding: SPACING.md, gap: SPACING.md, paddingBottom: 40 },
  card: { ...CARD },
  sectionTitle: { ...TYPE.section, marginBottom: 8 },
  sectionSub: { ...TYPE.caption, marginBottom: 12, marginTop: -4 },
  toggleRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 48 },
  toggleCopy: { flex: 1, paddingRight: 12 },
  toggleTitle: { fontFamily: FONTS.sansSemibold, fontSize: 13, color: COLORS.green, marginBottom: 2 },
  toggleSub: { ...TYPE.caption },
  divider: { height: 1, backgroundColor: COLORS.line, marginVertical: 8 },
  brokerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surfaceSoft,
    borderWidth: 1,
    borderColor: COLORS.line,
    padding: 12,
    borderRadius: RADIUS.md,
    marginBottom: 8,
  },
  brokerName: { fontFamily: FONTS.serif, fontSize: 15, color: COLORS.green, marginBottom: 3 },
  statusRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  dot: { width: 6, height: 6, borderRadius: 3, backgroundColor: COLORS.emerald },
  dotIdle: { backgroundColor: COLORS.dim },
  brokerStatus: { fontFamily: FONTS.sansMedium, fontSize: 11, color: COLORS.emerald },
  idle: { color: COLORS.dim },
  mono: { fontFamily: FONTS.mono, fontSize: 10, color: COLORS.dim, marginTop: 2 },
  smallBtn: {
    ...PILL_BTN,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    paddingVertical: 8,
    paddingHorizontal: 14,
    minHeight: 40,
  },
  smallBtnText: { fontFamily: FONTS.sansSemibold, fontSize: 11.5, color: COLORS.green },
  linkBtn: { backgroundColor: COLORS.goldTint, borderColor: COLORS.goldBorder },
  linkBtnText: { color: COLORS.goldDark },
  fieldLabel: { ...TYPE.label, marginTop: 8, marginBottom: 6 },
  input: {
    minHeight: 44,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    borderRadius: RADIUS.sm,
    paddingHorizontal: 12,
    fontFamily: FONTS.sansMedium,
    fontSize: 14,
    color: COLORS.green,
    backgroundColor: COLORS.surface,
  },
  docRow: { flexDirection: 'row', alignItems: 'center', gap: 10, minHeight: 44 },
  docTitle: { fontFamily: FONTS.sansSemibold, fontSize: 12.5, color: COLORS.green },
  docSub: { fontFamily: FONTS.sans, fontSize: 10.5, color: COLORS.dim, marginTop: 1 },
  docHit: { minHeight: 44, justifyContent: 'center', paddingLeft: 8 },
  link: { fontFamily: FONTS.sansSemibold, fontSize: 12, color: COLORS.emerald },
  verified: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: COLORS.emeraldSoft,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: RADIUS.pill,
  },
  verifiedText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10.5,
    color: COLORS.emerald,
    letterSpacing: 0.3,
    textTransform: 'uppercase',
  },
  grievance: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', minHeight: 44 },
  trustFooter: { alignItems: 'center', gap: 6, paddingHorizontal: SPACING.md },
  trustText: { fontFamily: FONTS.sans, fontSize: 10.5, color: COLORS.dim, textAlign: 'center' },
});
