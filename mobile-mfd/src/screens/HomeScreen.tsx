import React from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useMfd } from '../context/MfdContext';
import { formatInr, formatPct } from '../lib/format';
import { MFD_ARN, MFD_NAME, MFD_ROLE_LABEL } from '../lib/mfdConfig';
import { fonts, palette, radius } from '../theme/tokens';
import {
  ChevronRightIcon,
  ShieldIcon,
  UploadIcon,
} from '../components/Icons';
import { AppButton, Card, Pill } from '../components/Primitives';
import { SikkaLogoMark } from '../components/SikkaLogo';

export const HomeScreen: React.FC = () => {
  const {
    portfolio,
    riskProfile,
    assignedBasket,
    setCasModalOpen,
    setRiskModalOpen,
    setActiveTab,
    openRequestSheet,
    session,
  } = useMfd();

  const equityTarget = assignedBasket.allocation
    .filter((a) => a.assetClass === 'Equity')
    .reduce((sum, a) => sum + a.pct, 0);
  const currentEquity = portfolio.assetClassPct.Equity;
  const driftDelta = currentEquity - equityTarget;

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.topRow}>
        <View style={styles.brandRow}>
          <SikkaLogoMark size={30} />
          <View>
            <Text style={styles.brandTitle}>Sikka Mutual Funds</Text>
            <Text style={styles.brandSub}>{MFD_ROLE_LABEL}</Text>
          </View>
        </View>
        <Pill
          label={portfolio.source === 'cas' ? 'LIVE CAS' : 'DEMO DATA'}
          tone={portfolio.source === 'cas' ? 'success' : 'bronze'}
        />
      </View>

      <Card dark style={styles.heroCard}>
        <View style={styles.heroTop}>
          <View>
            <Text style={styles.heroLabel}>MUTUAL FUND CORPUS</Text>
            <Text style={styles.heroValue}>{formatInr(portfolio.totalValueInr)}</Text>
            <Text style={styles.heroMeta}>
              {portfolio.schemeCount} schemes · {portfolio.asOfLabel}
            </Text>
          </View>
        </View>

        <View style={styles.dividerDark} />

        <View style={styles.assignedRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.heroLabel}>ASSIGNED MF BASKET</Text>
            <View style={styles.basketBadgeRow}>
              <Text style={styles.basketName}>{assignedBasket.name}</Text>
              <Pill label="Regular Growth" tone="acid" />
            </View>
            <Text style={styles.heroMeta}>
              {assignedBasket.horizon} · Risk score {riskProfile.score}/15
            </Text>
          </View>
        </View>

        <View style={styles.heroActions}>
          <AppButton
            label="Upload CAS PDF"
            variant="acid"
            icon={<UploadIcon size={16} color={palette.ink} />}
            onPress={() => setCasModalOpen(true)}
            style={{ flex: 1 }}
          />
          <AppButton
            label="Retake Profile"
            variant="outline"
            onPress={() => setRiskModalOpen(true)}
            style={{ flex: 1 }}
          />
        </View>
      </Card>

      <View style={styles.statGrid}>
        <Card style={styles.statCard}>
          <Text style={styles.statLabel}>EQUITY ALLOCATION</Text>
          <Text style={styles.statValue}>{formatPct(currentEquity, 0)}</Text>
          <Text style={styles.statNote}>Target {equityTarget}% ({driftDelta >= 0 ? '+' : ''}{driftDelta}%)</Text>
        </Card>
        <Card style={styles.statCard}>
          <Text style={styles.statLabel}>ALERTS TO REVIEW</Text>
          <Text style={styles.statValue}>
            {portfolio.concentrationAlerts.length + portfolio.duplicateFolioAlerts.length}
          </Text>
          <Text style={styles.statNote}>Concentration &amp; folios</Text>
        </Card>
      </View>

      <Card style={styles.actionCard}>
        <Text style={styles.sectionEyebrow}>NEXT ACTION</Text>
        <Text style={styles.sectionTitle}>
          Review your {assignedBasket.name} Regular Growth basket
        </Text>
        <Text style={styles.sectionCopy}>
          {assignedBasket.description}
        </Text>
        <View style={styles.rowButtons}>
          <AppButton
            label="Request SIP / Lumpsum"
            variant="primary"
            onPress={() => openRequestSheet(assignedBasket)}
            style={{ flex: 1 }}
          />
          <AppButton
            label="View Schemes"
            variant="outline"
            onPress={() => setActiveTab('baskets')}
          />
        </View>
      </Card>

      <Pressable
        onPress={() => setActiveTab('portfolio')}
        style={({ pressed }) => [styles.linkRow, pressed && { opacity: 0.8 }]}
      >
        <View style={{ flex: 1 }}>
          <Text style={styles.linkTitle}>Inspect holdings &amp; allocation drift</Text>
          <Text style={styles.linkSub}>
            Filter schemes by Equity, Debt, Hybrid, or Arbitrage
          </Text>
        </View>
        <ChevronRightIcon />
      </Pressable>

      <Pressable
        onPress={() => setActiveTab('account')}
        style={({ pressed }) => [styles.linkRow, pressed && { opacity: 0.8 }]}
      >
        <View style={styles.shieldWrap}>
          <ShieldIcon size={17} color={palette.ink} />
        </View>
        <View style={{ flex: 1 }}>
          <Text style={styles.linkTitle}>
            {session ? (session.isGuest ? 'Guest Demo Mode active' : session.email) : 'Sign in or try Demo Mode'}
          </Text>
          <Text style={styles.linkSub}>
            {MFD_NAME} · {MFD_ARN}
          </Text>
        </View>
        <ChevronRightIcon />
      </Pressable>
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
    paddingBottom: 28,
    gap: 14,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    marginBottom: 2,
  },
  brandRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  brandTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 20,
    color: palette.ink,
    lineHeight: 22,
  },
  brandSub: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    color: palette.inkMuted,
  },
  heroCard: {
    padding: 18,
    gap: 14,
  },
  heroTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  heroLabel: {
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.8,
    color: '#A9B5A8',
  },
  heroValue: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 34,
    color: palette.surface,
    marginTop: 4,
    fontVariant: ['tabular-nums'],
  },
  heroMeta: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#C7CFC6',
    marginTop: 3,
  },
  dividerDark: {
    height: 1,
    backgroundColor: '#2B3B2B',
  },
  assignedRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  basketBadgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginTop: 5,
  },
  basketName: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 22,
    color: palette.surface,
  },
  heroActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 4,
  },
  statGrid: {
    flexDirection: 'row',
    gap: 12,
  },
  statCard: {
    flex: 1,
    padding: 14,
  },
  statLabel: {
    fontFamily: fonts.monoMedium,
    fontSize: 10,
    letterSpacing: 0.6,
    color: palette.inkMuted,
  },
  statValue: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 26,
    color: palette.ink,
    marginTop: 6,
    fontVariant: ['tabular-nums'],
  },
  statNote: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  actionCard: {
    gap: 8,
  },
  sectionEyebrow: {
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.7,
    color: palette.bronze,
  },
  sectionTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 21,
    color: palette.ink,
  },
  sectionCopy: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
  },
  rowButtons: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 6,
  },
  linkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.md,
    padding: 14,
  },
  shieldWrap: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: palette.forestSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  linkTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  linkSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 2,
  },
});
