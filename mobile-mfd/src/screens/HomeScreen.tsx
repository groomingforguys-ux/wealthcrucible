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
  CheckCircleIcon,
  ChevronRightIcon,
  ShieldIcon,
  UploadIcon,
} from '../components/Icons';
import { AppButton, Card } from '../components/Primitives';
import { SikkaLogoMark } from '../components/SikkaLogo';

export const HomeScreen: React.FC = () => {
  const {
    portfolio,
    riskProfile,
    assignedBasket,
    checklist,
    updateChecklist,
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

  const checklistItems = [
    {
      id: 'suitability',
      label: 'Complete Mutual Fund Suitability Profile',
      done: checklist.suitabilityDone,
      onPress: () => setRiskModalOpen(true),
    },
    {
      id: 'cas',
      label: 'Upload MFCentral / CAS PDF to check existing folios',
      done: checklist.casUploaded,
      onPress: () => setActiveTab('portfolio'),
    },
    {
      id: 'call',
      label: 'Book 1-on-1 MFD Onboarding & KYC Call',
      done: checklist.callBooked,
      onPress: () => openRequestSheet(assignedBasket),
    },
    {
      id: 'basket',
      label: 'Review & approve Regular Growth Basket allocation',
      done: checklist.basketReviewed,
      onPress: () => setActiveTab('baskets'),
    },
  ];
  const doneCount = checklistItems.filter((item) => item.done).length;
  const allDone = doneCount === checklistItems.length;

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
            <Text selectable style={styles.brandSub}>
              {MFD_ROLE_LABEL}
            </Text>
          </View>
        </View>
      </View>

      {/* Matched Regular Growth Basket Hero Card (Never Empty) */}
      <Card dark style={styles.heroCard}>
        <View style={styles.heroTop}>
          <View style={{ flex: 1 }}>
            <Text style={styles.heroLabel}>MATCHED REGULAR GROWTH BASKET</Text>
            <Text style={styles.basketName}>{assignedBasket.name} Basket</Text>
            <Text style={styles.heroMeta}>
              {assignedBasket.horizon} · Risk score {riskProfile.score}/100 · ₹0 Client Fee
            </Text>
          </View>
        </View>

        <View style={styles.allocTrack}>
          {assignedBasket.allocation.map((a, idx) => (
            <View
              key={a.label}
              style={{
                flex: a.pct,
                height: '100%',
                backgroundColor:
                  idx === 0
                    ? palette.acid
                    : idx === 1
                    ? palette.bronze
                    : '#647962',
              }}
            />
          ))}
        </View>

        <View style={styles.dividerDark} />

        <View style={styles.corpusRow}>
          <View>
            <Text style={styles.heroLabel}>PORTFOLIO VALUE</Text>
            <Text style={styles.heroValue}>{formatInr(portfolio.totalValueInr)}</Text>
            <Text style={styles.heroMeta}>
              {portfolio.schemeCount} schemes · {portfolio.asOfLabel}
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

      {/* Persistent 4-Step Activation Checklist */}
      {!checklist.dismissed && (
        <Card style={styles.checklistCard}>
          <View style={styles.checklistHeader}>
            <View style={{ flex: 1 }}>
              <Text style={styles.checklistTitle}>Getting Started Checklist</Text>
              <Text style={styles.checklistCount}>
                {doneCount} of {checklistItems.length} complete
              </Text>
            </View>
            {allDone ? (
              <Pressable
                onPress={() => updateChecklist({ dismissed: true })}
                hitSlop={8}
              >
                <Text style={styles.dismissText}>Dismiss</Text>
              </Pressable>
            ) : null}
          </View>

          <View style={styles.checkBarTrack}>
            <View
              style={[
                styles.checkBarFill,
                { width: `${(doneCount / checklistItems.length) * 100}%` },
              ]}
            />
          </View>

          <View style={styles.checklistRows}>
            {checklistItems.map((item) => (
              <Pressable
                key={item.id}
                onPress={item.onPress}
                style={({ pressed }) => [
                  styles.checkRow,
                  pressed && { opacity: 0.78 },
                ]}
              >
                {item.done ? (
                  <CheckCircleIcon size={19} color={palette.success} />
                ) : (
                  <View style={styles.checkCircleEmpty} />
                )}
                <Text
                  style={[
                    styles.checkLabel,
                    item.done && styles.checkLabelDone,
                  ]}
                >
                  {item.label}
                </Text>
                <ChevronRightIcon size={15} />
              </Pressable>
            ))}
          </View>
        </Card>
      )}

      <View style={styles.statGrid}>
        <Card style={styles.statCard}>
          <Text style={styles.statLabel}>EQUITY ALLOCATION</Text>
          <Text style={styles.statValue}>{formatPct(currentEquity, 0)}</Text>
          <Text style={styles.statNote}>
            Target {equityTarget}% ({driftDelta >= 0 ? '+' : ''}
            {driftDelta}%)
          </Text>
        </Card>
        <Card style={styles.statCard}>
          <Text style={styles.statLabel}>ALERTS TO REVIEW</Text>
          <Text style={styles.statValue}>
            {portfolio.concentrationAlerts.length +
              portfolio.duplicateFolioAlerts.length}
          </Text>
          <Text style={styles.statNote}>Concentration &amp; folios</Text>
        </Card>
      </View>

      <Pressable
        onPress={() => setActiveTab('account')}
        style={({ pressed }) => [styles.linkRow, pressed && { opacity: 0.8 }]}
      >
        <View style={styles.shieldWrap}>
          <ShieldIcon size={17} color={palette.ink} />
        </View>
        <View style={{ flex: 1 }}>
          <Text style={styles.linkTitle}>
            {session
              ? session.isGuest
                ? 'Guest Demo Mode active'
                : session.email
              : 'Sign in or try Demo Mode'}
          </Text>
          <Text selectable style={styles.linkSub}>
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
    gap: 12,
  },
  heroTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  heroLabel: {
    fontFamily: fonts.monoMedium,
    fontSize: 10,
    letterSpacing: 0.7,
    color: '#A9B5A8',
  },
  basketName: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 26,
    color: palette.surface,
    marginTop: 3,
  },
  allocTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 99,
    overflow: 'hidden',
    gap: 2,
  },
  dividerDark: {
    height: 1,
    backgroundColor: '#2B3B2B',
  },
  corpusRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  heroValue: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 30,
    color: palette.surface,
    marginTop: 3,
    fontVariant: ['tabular-nums'],
  },
  heroMeta: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#C7CFC6',
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  heroActions: {
    flexDirection: 'row',
    gap: 10,
    marginTop: 4,
  },
  checklistCard: {
    gap: 10,
  },
  checklistHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  checklistTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 19,
    color: palette.ink,
  },
  checklistCount: {
    fontFamily: fonts.monoMedium,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  dismissText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.inkSecondary,
    textDecorationLine: 'underline',
  },
  checkBarTrack: {
    height: 5,
    borderRadius: 99,
    backgroundColor: palette.surfaceMuted,
    overflow: 'hidden',
  },
  checkBarFill: {
    height: '100%',
    backgroundColor: palette.ink,
    borderRadius: 99,
  },
  checklistRows: {
    gap: 4,
    marginTop: 2,
  },
  checkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingVertical: 10,
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  checkCircleEmpty: {
    width: 19,
    height: 19,
    borderRadius: 10,
    borderWidth: 1.8,
    borderColor: palette.borderStrong,
  },
  checkLabel: {
    flex: 1,
    fontFamily: fonts.sansMedium,
    fontSize: 13,
    color: palette.ink,
  },
  checkLabelDone: {
    color: palette.inkMuted,
    textDecorationLine: 'line-through',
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
