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
import { STAGGER_MS } from '../lib/motion';
import { AppButton, Card } from '../components/Primitives';
import { AnimatedBar, AnimatedNumber, FadeInView } from '../components/Motion';
import { SikkaLogo } from '../components/SikkaLogo';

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
  const currentEquity = portfolio?.assetClassPct.Equity ?? 0;
  const driftDelta = currentEquity - equityTarget;

  const checklistItems = [
    {
      id: 'suitability',
      label: 'Suitability profile',
      done: checklist.suitabilityDone,
      onPress: () => setRiskModalOpen(true),
    },
    {
      id: 'cas',
      label: 'Upload CAS PDF',
      done: checklist.casUploaded,
      onPress: () => setActiveTab('portfolio'),
    },
    {
      id: 'call',
      label: 'Book onboarding call',
      done: checklist.callBooked,
      onPress: () => openRequestSheet(assignedBasket),
    },
    {
      id: 'basket',
      label: 'Review basket allocation',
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
      <FadeInView delay={0}>
        <View style={styles.topRow}>
          <View style={styles.brandBlock}>
            <SikkaLogo />
            <Text selectable style={styles.brandSub}>
              {MFD_ROLE_LABEL}
            </Text>
          </View>
        </View>
      </FadeInView>

      {/* Matched Regular Growth Basket Hero Card (Never Empty) */}
      <FadeInView delay={STAGGER_MS}>
        <Card dark style={styles.heroCard}>
          <View style={styles.heroTop}>
            <View style={{ flex: 1 }}>
              <Text style={styles.heroLabel}>Your basket</Text>
              <Text style={styles.basketName}>{assignedBasket.name} Basket</Text>
              <Text style={styles.heroMeta}>
                {assignedBasket.horizon} · {riskProfile.score}/100 · ₹0 fee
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
            {portfolio ? (
              <View>
                <Text style={styles.heroLabel}>Portfolio value</Text>
                <AnimatedNumber
                  value={portfolio.totalValueInr}
                  formatter={(v) => formatInr(v)}
                  style={styles.heroValue}
                  delay={0.08}
                />
                <Text style={styles.heroMeta}>
                  {portfolio.schemeCount} schemes · {portfolio.asOfLabel}
                </Text>
              </View>
            ) : (
              <View>
                <Text style={styles.heroLabel}>Your portfolio</Text>
                <Text style={styles.emptyHeroTitle}>No portfolio uploaded yet</Text>
                <Text style={styles.heroMeta}>
                  Upload your CAS PDF to check overlap and drift
                </Text>
              </View>
            )}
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
      </FadeInView>

      {/* Persistent 4-Step Activation Checklist */}
      {!checklist.dismissed && (
        <FadeInView delay={STAGGER_MS * 2}>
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

            <AnimatedBar
              pct={(doneCount / checklistItems.length) * 100}
              color={palette.ink}
              trackColor={palette.surfaceMuted}
              height={5}
              delay={120}
            />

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
        </FadeInView>
      )}

      {portfolio && Math.abs(driftDelta) >= 4 ? (
        <FadeInView delay={STAGGER_MS * 2.5}>
          <Pressable
            onPress={() => setActiveTab('portfolio')}
            style={({ pressed }) => [
              styles.driftRow,
              pressed && { opacity: 0.85 },
            ]}
          >
            <View style={styles.driftDot} />
            <Text style={styles.driftRowText}>
              Drift detected — review next month&apos;s SIP split
            </Text>
            <ChevronRightIcon size={15} />
          </Pressable>
        </FadeInView>
      ) : null}

      {portfolio ? (
        <FadeInView delay={STAGGER_MS * 3}>
          <View style={styles.statGrid}>
            <Card style={styles.statCard}>
              <Text style={styles.statLabel}>Equity</Text>
              <AnimatedNumber
                value={currentEquity}
                formatter={(v) => formatPct(v, 0)}
                style={styles.statValue}
                delay={0.14}
              />
              <Text style={styles.statNote}>
                Target {equityTarget}% ({driftDelta >= 0 ? '+' : ''}
                {driftDelta}%)
              </Text>
            </Card>
            <Card style={styles.statCard}>
              <Text style={styles.statLabel}>Alerts</Text>
              <AnimatedNumber
                value={
                  portfolio.concentrationAlerts.length +
                  portfolio.duplicateFolioAlerts.length
                }
                formatter={(v) => `${Math.round(v)}`}
                style={styles.statValue}
                delay={0.18}
              />
              <Text style={styles.statNote}>To review</Text>
            </Card>
          </View>
        </FadeInView>
      ) : null}

      <FadeInView delay={STAGGER_MS * 4}>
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
      </FadeInView>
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
  brandBlock: {
    gap: 3,
  },
  brandSub: {
    fontFamily: fonts.sans,
    fontSize: 11,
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
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: '#A9B5A8',
  },
  basketName: {
    fontFamily: fonts.displayBold,
    fontSize: 24,
    letterSpacing: -0.6,
    color: palette.surface,
    marginTop: 2,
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
    fontFamily: fonts.displayBold,
    fontSize: 30,
    letterSpacing: -0.9,
    color: palette.surface,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  emptyHeroTitle: {
    fontFamily: fonts.display,
    fontSize: 19,
    letterSpacing: -0.4,
    color: palette.surface,
    marginTop: 3,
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
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
  },
  statValue: {
    fontFamily: fonts.displayBold,
    fontSize: 26,
    letterSpacing: -0.8,
    color: palette.ink,
    marginTop: 4,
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
  driftRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: palette.warningSoft,
    borderWidth: 1,
    borderColor: '#EAD4B2',
    borderRadius: radius.md,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  driftDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: palette.bronze,
  },
  driftRowText: {
    flex: 1,
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
  },
});
