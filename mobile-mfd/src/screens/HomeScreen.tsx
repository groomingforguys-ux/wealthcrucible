import React, { useMemo, useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useMfd } from '../context/MfdContext';
import { formatInr, formatPct } from '../lib/format';
import { MFD_ARN, MFD_ROLE_LABEL } from '../lib/mfdConfig';
import { STAGGER_MS } from '../lib/motion';
import { fonts, palette, radius } from '../theme/tokens';
import type { AssetClass } from '../types';
import {
  CheckCircleIcon,
  ChevronRightIcon,
  UploadIcon,
} from '../components/Icons';
import { AppButton, Card } from '../components/Primitives';
import { AnimatedNumber, FadeInView } from '../components/Motion';
import { SikkaLogo } from '../components/SikkaLogo';
import { PlanSimulatorSheet } from '../sheets/PlanSimulatorSheet';
import { BasketCompareSheet } from '../sheets/BasketCompareSheet';

export const HomeScreen: React.FC = () => {
  const {
    portfolio,
    pendingOrder,
    riskProfile,
    suitabilityDraft,
    assignedBasket,
    setCasModalOpen,
    setRiskModalOpen,
    setActiveTab,
    openRequestSheet,
  } = useMfd();

  const [simOpen, setSimOpen] = useState(false);
  const [compareOpen, setCompareOpen] = useState(false);

  const defaultSip = riskProfile.sipInr || suitabilityDraft.sipInr || 25000;
  const defaultLump = riskProfile.lumpsumInr || suitabilityDraft.lumpsumInr || 100000;

  const allocationLegend = useMemo(() => {
    const totals: Partial<Record<AssetClass, number>> = {};
    for (const item of assignedBasket.allocation) {
      totals[item.assetClass] = (totals[item.assetClass] || 0) + item.pct;
    }
    const order: AssetClass[] = ['Equity', 'Debt', 'Hybrid', 'Arbitrage'];
    return order
      .filter((k) => (totals[k] || 0) > 0)
      .map((k) => `${totals[k]}% ${k}`)
      .join(' · ');
  }, [assignedBasket]);

  const equityTarget = assignedBasket.allocation
    .filter((a) => a.assetClass === 'Equity')
    .reduce((sum, a) => sum + a.pct, 0);
  const currentEquity = portfolio?.assetClassPct.Equity ?? 0;
  const currentDebtGold = Math.max(0, 100 - currentEquity);
  const debtGoldTarget = Math.max(0, 100 - equityTarget);
  const driftDelta = currentEquity - equityTarget;

  const handleStartInvesting = (sipOverride?: number, lumpOverride?: number) => {
    openRequestSheet(assignedBasket, {
      intent: suitabilityDraft.investmentMode || 'SIP',
      sipAmountInr: sipOverride ?? defaultSip,
      lumpsumAmountInr: lumpOverride ?? defaultLump,
    });
  };

  const checklistItems = [
    {
      id: 'suitability',
      done: true,
      title: 'Suitability Check-in',
      sub: `Score ${riskProfile.score}/100 · Tap to adjust`,
      onPress: () => setRiskModalOpen(true),
    },
    {
      id: 'matched',
      done: true,
      title: 'Basket Matched',
      sub: `${assignedBasket.name} · Tap to compare all 3`,
      onPress: () => setCompareOpen(true),
    },
    {
      id: 'cas',
      done: Boolean(portfolio),
      title: 'Import Existing Funds (CAS)',
      sub: 'Unlock overlap & drift X-Ray',
      onPress: () => setCasModalOpen(true),
    },
    {
      id: 'activate',
      done: Boolean(pendingOrder),
      title: 'Activate SIP / eMandate',
      sub: pendingOrder ? `Submitted · Ref #${pendingOrder.leadId}` : 'Pending',
      onPress: () => handleStartInvesting(),
    },
  ];
  const doneCount = checklistItems.filter((c) => c.done).length;

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <FadeInView delay={0}>
        <View style={styles.brandBlock}>
          <SikkaLogo />
          <Text selectable style={styles.brandSub}>
            {MFD_ROLE_LABEL}
            {MFD_ARN ? ` · ${MFD_ARN}` : ''}
          </Text>
        </View>
      </FadeInView>

      {!portfolio ? (
        /* STATE A: Interactive Pre-Investment Home */
        <>
          <FadeInView delay={STAGGER_MS}>
            <Card dark style={styles.heroCard}>
              <View style={styles.heroTop}>
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.heroLabel}>Your matched plan</Text>
                  <Text style={styles.basketName}>
                    {assignedBasket.name} Basket
                  </Text>
                  <Text style={styles.heroMeta}>
                    {assignedBasket.horizon} · ₹0 client fee
                  </Text>
                </View>
                <Pressable
                  onPress={() => setRiskModalOpen(true)}
                  hitSlop={8}
                  style={styles.editFitPill}
                >
                  <Text style={styles.editFitText}>Edit fit</Text>
                </Pressable>
              </View>

              <Pressable
                onPress={() => setCompareOpen(true)}
                style={({ pressed }) => [
                  styles.allocSection,
                  pressed && { opacity: 0.85 },
                ]}
              >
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
                <View style={styles.allocLegendRow}>
                  <Text style={styles.allocLegend}>{allocationLegend}</Text>
                  <Text style={styles.detailsLink}>Details →</Text>
                </View>
              </Pressable>

              <View style={styles.heroActions}>
                <AppButton
                  label="Start Investing"
                  variant="acid"
                  onPress={() => handleStartInvesting()}
                  style={{ flex: 1 }}
                />
                <AppButton
                  label="Simulate Plan"
                  variant="outline"
                  onPress={() => setSimOpen(true)}
                  style={{ flex: 1 }}
                />
              </View>
            </Card>
          </FadeInView>

          {pendingOrder ? (
            <FadeInView delay={STAGGER_MS * 1.4}>
              <Card style={styles.statusCard}>
                <View style={styles.statusHead}>
                  <CheckCircleIcon size={16} color={palette.success} />
                  <Text style={styles.statusTitle}>
                    Plan submitted · Ref #{pendingOrder.leadId}
                  </Text>
                </View>
                <Text style={styles.statusSub}>
                  KYC &amp; BSE/MFU mandate link sent · {pendingOrder.submittedAt}
                </Text>
              </Card>
            </FadeInView>
          ) : null}

          {/* Setup Progress Card (X of 4 done) */}
          <FadeInView delay={STAGGER_MS * 2}>
            <Card style={styles.checklistCard}>
              <View style={styles.checklistHeader}>
                <Text style={styles.checklistTitle}>Setup Progress</Text>
                <Text style={styles.checklistCount}>
                  {doneCount} of {checklistItems.length} done
                </Text>
              </View>
              {checklistItems.map((item, idx) => (
                <Pressable
                  key={item.id}
                  onPress={item.onPress}
                  style={({ pressed }) => [
                    styles.checkRow,
                    idx > 0 && styles.checkDivider,
                    pressed && { opacity: 0.78 },
                  ]}
                >
                  {item.done ? (
                    <CheckCircleIcon size={19} color={palette.success} />
                  ) : (
                    <View style={styles.emptyCircle} />
                  )}
                  <View style={styles.checkBody}>
                    <Text style={styles.checkTitle}>{item.title}</Text>
                    <Text style={styles.checkSub}>{item.sub}</Text>
                  </View>
                  <ChevronRightIcon size={15} />
                </Pressable>
              ))}
            </Card>
          </FadeInView>
        </>
      ) : (
        /* STATE B: Invested / Portfolio Active Dashboard */
        <>
          <FadeInView delay={STAGGER_MS}>
            <Card dark style={styles.heroCard}>
              <View style={styles.heroTop}>
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.heroLabel}>Portfolio value</Text>
                  <AnimatedNumber
                    value={portfolio.totalValueInr}
                    formatter={(v) => formatInr(v)}
                    style={styles.portfolioValue}
                    delay={0.08}
                  />
                  <Text style={styles.heroMeta}>
                    {portfolio.schemeCount} schemes · {portfolio.asOfLabel}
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

              <View style={styles.heroActions}>
                <AppButton
                  label="Invest More"
                  variant="acid"
                  onPress={() => handleStartInvesting()}
                  style={{ flex: 1 }}
                />
                <AppButton
                  label="Upload CAS"
                  variant="outline"
                  icon={<UploadIcon size={15} color={palette.ink} />}
                  onPress={() => setCasModalOpen(true)}
                  style={{ flex: 1 }}
                />
              </View>
            </Card>
          </FadeInView>

          {Math.abs(driftDelta) >= 4 ? (
            <FadeInView delay={STAGGER_MS * 1.5}>
              <Pressable
                onPress={() => setActiveTab('portfolio')}
                style={({ pressed }) => [
                  styles.driftRow,
                  pressed && { opacity: 0.85 },
                ]}
              >
                <View style={styles.driftDot} />
                <Text style={styles.driftRowText}>
                  Drift detected ({driftDelta >= 0 ? '+' : ''}
                  {Math.round(driftDelta)}% equity) — review next SIP split
                </Text>
                <ChevronRightIcon size={15} />
              </Pressable>
            </FadeInView>
          ) : null}

          <FadeInView delay={STAGGER_MS * 2}>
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
                  {Math.round(driftDelta)}%)
                </Text>
              </Card>
              <Card style={styles.statCard}>
                <Text style={styles.statLabel}>Debt &amp; Gold</Text>
                <AnimatedNumber
                  value={currentDebtGold}
                  formatter={(v) => formatPct(v, 0)}
                  style={styles.statValue}
                  delay={0.18}
                />
                <Text style={styles.statNote}>Target {debtGoldTarget}%</Text>
              </Card>
            </View>
          </FadeInView>

          <AppButton
            label="Simulate Next SIP"
            variant="outline"
            onPress={() => setSimOpen(true)}
          />
        </>
      )}

      <PlanSimulatorSheet
        visible={simOpen}
        basket={assignedBasket}
        initialSipInr={defaultSip}
        initialLumpsumInr={defaultLump}
        onClose={() => setSimOpen(false)}
        onStartPlan={({ sipInr, lumpsumInr }) => {
          setSimOpen(false);
          handleStartInvesting(sipInr, lumpsumInr);
        }}
      />

      <BasketCompareSheet
        visible={compareOpen}
        assignedBasketId={assignedBasket.id}
        onClose={() => setCompareOpen(false)}
        onSelectBasket={(b) => {
          setCompareOpen(false);
          if (b.id === assignedBasket.id) {
            handleStartInvesting();
          } else {
            setActiveTab('baskets');
          }
        }}
      />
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
  brandBlock: {
    gap: 4,
  },
  brandSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  heroCard: {
    minHeight: 195,
    padding: 18,
    borderRadius: radius.lg,
    justifyContent: 'space-between',
    gap: 15,
  },
  heroTop: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 12,
  },
  heroLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: '#A5B0A4',
  },
  basketName: {
    fontFamily: fonts.displayBold,
    fontSize: 25,
    letterSpacing: -0.7,
    color: palette.surface,
  },
  portfolioValue: {
    fontFamily: fonts.displayBold,
    fontSize: 30,
    letterSpacing: -0.9,
    color: palette.acid,
    fontVariant: ['tabular-nums'],
  },
  heroMeta: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    color: '#C7CFC6',
    marginTop: 1,
    fontVariant: ['tabular-nums'],
  },
  editFitPill: {
    backgroundColor: 'rgba(255,255,255,0.1)',
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.16)',
    borderRadius: radius.pill,
    paddingHorizontal: 11,
    paddingVertical: 5,
  },
  editFitText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.bg,
  },
  allocSection: {
    gap: 7,
  },
  allocTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 99,
    overflow: 'hidden',
    gap: 2,
  },
  allocLegendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  allocLegend: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: '#C7CFC6',
    fontVariant: ['tabular-nums'],
    flex: 1,
  },
  detailsLink: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.acid,
  },
  heroActions: {
    flexDirection: 'row',
    gap: 10,
  },
  statusCard: {
    backgroundColor: palette.successSoft,
    borderColor: '#C2DEC9',
    gap: 4,
    paddingVertical: 13,
    paddingHorizontal: 14,
  },
  statusHead: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 7,
  },
  statusTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  statusSub: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: palette.inkSecondary,
    paddingLeft: 23,
  },
  checklistCard: {
    padding: 0,
    overflow: 'hidden',
  },
  checklistHeader: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingTop: 14,
    paddingBottom: 10,
    borderBottomWidth: 1,
    borderBottomColor: palette.border,
  },
  checklistTitle: {
    fontFamily: fonts.display,
    fontSize: 16.5,
    letterSpacing: -0.3,
    color: palette.ink,
  },
  checklistCount: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.success,
    fontVariant: ['tabular-nums'],
  },
  checkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 13,
  },
  checkDivider: {
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  emptyCircle: {
    width: 19,
    height: 19,
    borderRadius: 9.5,
    borderWidth: 1.5,
    borderColor: palette.borderStrong,
  },
  checkBody: {
    flex: 1,
    gap: 2,
  },
  checkTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  checkSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  driftRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: palette.warningSoft,
    borderWidth: 1,
    borderColor: 'rgba(198, 139, 75, 0.3)',
    borderRadius: radius.md,
    paddingVertical: 12,
    paddingHorizontal: 14,
  },
  driftDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    backgroundColor: palette.bronze,
  },
  driftRowText: {
    flex: 1,
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  statGrid: {
    flexDirection: 'row',
    gap: 10,
  },
  statCard: {
    flex: 1,
    gap: 3,
    padding: 15,
  },
  statLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
  },
  statValue: {
    fontFamily: fonts.displayBold,
    fontSize: 24,
    letterSpacing: -0.7,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  statNote: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
});
