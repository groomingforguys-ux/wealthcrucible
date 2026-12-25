import React, { useMemo, useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { useMfd } from '../context/MfdContext';
import { formatInr, formatPct, formatSignedPct } from '../lib/format';
import { STAGGER_MS } from '../lib/motion';
import { computeDriftAwareSipSplit } from '../lib/sipRouter';
import { fonts, palette, radius } from '../theme/tokens';
import type { AssetClass } from '../types';
import { AlertIcon, ChevronRightIcon, SearchIcon, SyncIcon, UploadIcon } from '../components/Icons';
import { AppButton, Card, Pill } from '../components/Primitives';
import { AnimatedBar, AnimatedNumber, FadeInView } from '../components/Motion';

const FILTERS: Array<'All' | AssetClass> = ['All', 'Equity', 'Debt', 'Hybrid', 'Arbitrage'];
const EQUITY_PCT_PRESETS = [20, 40, 60, 80, 90];
const QUICK_SIP_PRESETS = [10000, 25000, 50000, 100000];

export const PortfolioScreen: React.FC = () => {
  const {
    portfolio,
    assignedBasket,
    riskProfile,
    setCasModalOpen,
    openRequestSheet,
  } = useMfd();

  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState<'All' | AssetClass>('All');
  const [sipAmount, setSipAmount] = useState<number>(() => {
    const seed = riskProfile.sipInr;
    return seed && seed >= 5000 ? seed : 25000;
  });
  const [showCasHelp, setShowCasHelp] = useState(false);
  const [quickEqPct, setQuickEqPct] = useState<number>(60);
  const [quickSip, setQuickSip] = useState<number>(
    riskProfile.sipInr && riskProfile.sipInr >= 5000 ? riskProfile.sipInr : 25000
  );
  const [expandedHoldingId, setExpandedHoldingId] = useState<string | null>(null);

  const targetByClass = useMemo(() => {
    const map: Record<AssetClass, number> = {
      Equity: 0,
      Debt: 0,
      Hybrid: 0,
      Arbitrage: 0,
    };
    for (const a of assignedBasket.allocation) {
      map[a.assetClass] += a.pct;
    }
    return map;
  }, [assignedBasket]);

  const filteredHoldings = useMemo(() => {
    if (!portfolio) return [];
    const q = query.trim().toLowerCase();
    return portfolio.holdings.filter((h) => {
      if (filter !== 'All' && h.assetClass !== filter) return false;
      if (!q) return true;
      return (
        h.name.toLowerCase().includes(q) ||
        h.amc.toLowerCase().includes(q) ||
        h.category.toLowerCase().includes(q) ||
        h.folio.toLowerCase().includes(q)
      );
    });
  }, [portfolio, query, filter]);

  if (!portfolio) {
    const quickRemaining = Math.max(0, 100 - quickEqPct);
    const nonEqTarget = targetByClass.Debt + targetByClass.Hybrid + targetByClass.Arbitrage;
    const debtShare = nonEqTarget > 0 ? targetByClass.Debt / nonEqTarget : 1;
    const quickDebt = Math.round(quickRemaining * debtShare);
    const quickHyb = Math.max(0, quickRemaining - quickDebt);
    const quickRouting = computeDriftAwareSipSplit({
      monthlySipInr: quickSip,
      targetSplit: {
        Equity: targetByClass.Equity,
        Debt: targetByClass.Debt,
        Hybrid: targetByClass.Hybrid + targetByClass.Arbitrage,
      },
      actualSplit: {
        Equity: quickEqPct,
        Debt: quickDebt,
        Hybrid: quickHyb,
      },
    });

    return (
      <ScrollView
        style={styles.screen}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <View style={styles.emptyHeader}>
          <Text style={styles.title}>Holdings</Text>
        </View>

        <Card style={styles.emptyStateCard}>
          <Text style={styles.emptyTitle}>Check your mutual funds</Text>
          <Text style={styles.emptyCopy}>
            Upload your CAMS, KFintech, or MFCentral CAS PDF to inspect
            holdings, overlap, and duplicate folios.
          </Text>
          <AppButton
            label="Upload CAS PDF"
            variant="acid"
            icon={<UploadIcon size={16} color={palette.ink} />}
            onPress={() => setCasModalOpen(true)}
            style={{ marginTop: 4 }}
          />
          <Pressable
            onPress={() => {
              Haptics.selectionAsync().catch(() => {});
              setShowCasHelp((v) => !v);
            }}
            style={styles.helpToggle}
          >
            <Text style={styles.helpToggleText}>
              {showCasHelp ? 'Hide CAS guide ▲' : 'How to get your CAS PDF in 60s ▼'}
            </Text>
          </Pressable>
          {showCasHelp ? (
            <View style={styles.casStepsBox}>
              <Text style={styles.casStepLine}>1. Open MFCentral or CAMS online portal</Text>
              <Text style={styles.casStepLine}>2. Request Detailed CAS (PDF sent to your email)</Text>
              <Text style={styles.casStepLine}>3. Upload the PDF here with your PAN password</Text>
            </View>
          ) : null}
        </Card>

        {/* Interactive Quick Drift Check (zero fake numbers) */}
        <Card dark style={styles.sipCard}>
          <View style={styles.sipHeader}>
            <Text style={styles.sipTitle}>Quick Drift Check</Text>
            <Pill
              label={quickRouting.status}
              tone={quickRouting.status === 'On Target' ? 'success' : 'acid'}
            />
          </View>
          <Text style={styles.sipSubNote}>
            Tap your rough current Equity % vs {assignedBasket.name} target ({targetByClass.Equity}%).
          </Text>

          <View style={styles.sipPresets}>
            {EQUITY_PCT_PRESETS.map((pct) => {
              const active = quickEqPct === pct;
              return (
                <Pressable
                  key={pct}
                  onPress={() => {
                    Haptics.selectionAsync().catch(() => {});
                    setQuickEqPct(pct);
                  }}
                  style={[styles.sipPresetBtn, active && styles.sipPresetActive]}
                >
                  <Text style={[styles.sipPresetText, active && styles.sipPresetTextActive]}>
                    {pct}%
                  </Text>
                </Pressable>
              );
            })}
          </View>

          <View style={styles.sipPresets}>
            {QUICK_SIP_PRESETS.map((amt) => {
              const active = quickSip === amt;
              return (
                <Pressable
                  key={amt}
                  onPress={() => {
                    Haptics.selectionAsync().catch(() => {});
                    setQuickSip(amt);
                  }}
                  style={[styles.sipPresetBtn, active && styles.sipPresetActive]}
                >
                  <Text style={[styles.sipPresetText, active && styles.sipPresetTextActive]}>
                    {formatInr(amt, true)}
                  </Text>
                </Pressable>
              );
            })}
          </View>

          <View style={styles.sipCompare}>
            <View style={styles.sipCol}>
              <Text style={styles.sipColLabel}>Standard SIP</Text>
              <Text style={styles.sipRowVal}>Eq {formatInr(quickRouting.standardInr.Equity)}</Text>
              <Text style={styles.sipRowVal}>Debt {formatInr(quickRouting.standardInr.Debt)}</Text>
              {quickRouting.standardInr.Hybrid > 0 ? (
                <Text style={styles.sipRowVal}>Hyb {formatInr(quickRouting.standardInr.Hybrid)}</Text>
              ) : null}
            </View>
            <View style={styles.sipDivider} />
            <View style={styles.sipCol}>
              <Text style={[styles.sipColLabel, { color: palette.acid }]}>
                Sikka Drift-Aware
              </Text>
              <Text style={[styles.sipRowVal, styles.sipRowHighlight]}>
                Eq {formatInr(quickRouting.routedInr.Equity)}
              </Text>
              <Text style={[styles.sipRowVal, styles.sipRowHighlight]}>
                Debt {formatInr(quickRouting.routedInr.Debt)}
              </Text>
              {quickRouting.routedInr.Hybrid > 0 ? (
                <Text style={[styles.sipRowVal, styles.sipRowHighlight]}>
                  Hyb {formatInr(quickRouting.routedInr.Hybrid)}
                </Text>
              ) : null}
            </View>
          </View>

          <Text style={styles.sipReason}>{quickRouting.reason}</Text>

          <AppButton
            label="Start This SIP"
            variant="acid"
            onPress={() =>
              openRequestSheet(assignedBasket, {
                intent: 'SIP',
                sipAmountInr: quickSip,
                note: `Quick Drift Check (${quickEqPct}% Eq → ${formatInr(quickSip)}/mo): Eq ${formatInr(quickRouting.routedInr.Equity)} · Debt ${formatInr(quickRouting.routedInr.Debt)}`,
              })
            }
          />
        </Card>

        <Card style={styles.mfcCard}>
          <View style={styles.mfcTop}>
            <View style={styles.mfcIconWrap}>
              <SyncIcon size={16} color={palette.ink} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.mfcTitle}>Auto-Sync via MFCentral (PAN + Mobile OTP)</Text>
              <Text style={styles.mfcSub}>
                One-tap RTA sync across all your mutual fund folios once live.
              </Text>
            </View>
          </View>
          <Pill label="Coming with ARN" tone="bronze" />
        </Card>
      </ScrollView>
    );
  }

  const allAlerts = [...portfolio.concentrationAlerts, ...portfolio.duplicateFolioAlerts];
  const sipRouting = computeDriftAwareSipSplit({
    monthlySipInr: sipAmount,
    targetSplit: {
      Equity: targetByClass.Equity,
      Debt: targetByClass.Debt,
      Hybrid: targetByClass.Hybrid + targetByClass.Arbitrage,
    },
    actualSplit: {
      Equity: portfolio.assetClassPct.Equity || 0,
      Debt: portfolio.assetClassPct.Debt || 0,
      Hybrid: (portfolio.assetClassPct.Hybrid || 0) + (portfolio.assetClassPct.Arbitrage || 0),
    },
  });
  const SIP_PRESETS = [10000, 25000, 50000, 100000];

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.topHeader}>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>Holdings</Text>
          <Text style={styles.eyebrow}>Uploaded CAS</Text>
        </View>
        <AppButton
          label="Upload CAS"
          variant="acid"
          icon={<UploadIcon size={15} color={palette.ink} />}
          onPress={() => setCasModalOpen(true)}
          style={{ minHeight: 40, paddingHorizontal: 12 }}
        />
      </View>

      <FadeInView delay={STAGGER_MS}>
        <Card style={styles.summaryCard}>
          <View style={styles.summaryRow}>
            <View>
              <Text style={styles.smallLabel}>Total value</Text>
              <AnimatedNumber
                value={portfolio.totalValueInr}
                formatter={(v) => formatInr(v)}
                style={styles.totalValue}
                delay={0.05}
              />
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <Text style={styles.smallLabel}>Schemes</Text>
              <AnimatedNumber
                value={portfolio.schemeCount}
                formatter={(v) => `${Math.round(v)}`}
                style={styles.totalValue}
                delay={0.08}
              />
            </View>
          </View>

          <View style={styles.allocSection}>
            <Text style={styles.subHeading}>
              Allocation vs {assignedBasket.name} Target
            </Text>
            {(['Equity', 'Debt', 'Hybrid', 'Arbitrage'] as AssetClass[]).map((cls, idx) => {
              const actual = portfolio.assetClassPct[cls] || 0;
              const target = targetByClass[cls] || 0;
              const drift = actual - target;
              return (
                <View key={cls} style={styles.barRow}>
                  <View style={styles.barTop}>
                    <Text style={styles.barLabel}>{cls}</Text>
                    <Text style={styles.barNums}>
                      {actual}% actual · {target}% target{' '}
                      <Text
                        style={{
                          color: Math.abs(drift) >= 8 ? palette.warning : palette.success,
                        }}
                      >
                        ({formatSignedPct(drift)})
                      </Text>
                    </Text>
                  </View>
                  <AnimatedBar
                    pct={actual}
                    color={
                      cls === 'Equity'
                        ? palette.ink
                        : cls === 'Debt'
                        ? palette.bronze
                        : cls === 'Hybrid'
                        ? '#5B7059'
                        : '#8A9889'
                    }
                    trackColor={palette.surfaceMuted}
                    height={7}
                    delay={idx * STAGGER_MS}
                  />
                </View>
              );
            })}
          </View>
        </Card>
      </FadeInView>

      {/* Next Month's Drift-Aware SIP Split Card */}
      <FadeInView delay={STAGGER_MS * 1.5}>
        <Card dark style={styles.sipCard}>
          <View style={styles.sipHeader}>
            <Text style={styles.sipTitle}>Next Month&apos;s SIP Split</Text>
            <Pill
              label={sipRouting.status}
              tone={sipRouting.status === 'On Target' ? 'success' : 'acid'}
            />
          </View>

          <View style={styles.sipPresets}>
            {SIP_PRESETS.map((amt) => {
              const active = sipAmount === amt;
              return (
                <Pressable
                  key={amt}
                  onPress={() => {
                    Haptics.selectionAsync().catch(() => {});
                    setSipAmount(amt);
                  }}
                  style={[styles.sipPresetBtn, active && styles.sipPresetActive]}
                >
                  <Text
                    style={[
                      styles.sipPresetText,
                      active && styles.sipPresetTextActive,
                    ]}
                  >
                    {formatInr(amt, true)}
                  </Text>
                </Pressable>
              );
            })}
          </View>

          <View style={styles.sipCompare}>
            <View style={styles.sipCol}>
              <Text style={styles.sipColLabel}>Standard Split</Text>
              <Text style={styles.sipRowVal}>
                Eq {formatInr(sipRouting.standardInr.Equity)}
              </Text>
              <Text style={styles.sipRowVal}>
                Debt {formatInr(sipRouting.standardInr.Debt)}
              </Text>
              {sipRouting.standardInr.Hybrid > 0 ? (
                <Text style={styles.sipRowVal}>
                  Hyb {formatInr(sipRouting.standardInr.Hybrid)}
                </Text>
              ) : null}
            </View>
            <View style={styles.sipDivider} />
            <View style={styles.sipCol}>
              <Text style={[styles.sipColLabel, { color: palette.acid }]}>
                Drift-Aware Split
              </Text>
              <Text style={[styles.sipRowVal, styles.sipRowHighlight]}>
                Eq {formatInr(sipRouting.routedInr.Equity)}
              </Text>
              <Text style={[styles.sipRowVal, styles.sipRowHighlight]}>
                Debt {formatInr(sipRouting.routedInr.Debt)}
              </Text>
              {sipRouting.routedInr.Hybrid > 0 ? (
                <Text style={[styles.sipRowVal, styles.sipRowHighlight]}>
                  Hyb {formatInr(sipRouting.routedInr.Hybrid)}
                </Text>
              ) : null}
            </View>
          </View>

          <Text style={styles.sipReason}>{sipRouting.reason}</Text>
          <Text style={styles.sipSubNote}>
            No selling · No exit-load drag · Client approval required
          </Text>

          <AppButton
            label="Approve This SIP Split"
            variant="acid"
            onPress={() => {
              const summary = `Drift-Aware SIP Split (${formatInr(sipAmount)}/mo): Eq ${formatInr(
                sipRouting.routedInr.Equity
              )} · Debt ${formatInr(sipRouting.routedInr.Debt)}${
                sipRouting.routedInr.Hybrid > 0
                  ? ` · Hyb ${formatInr(sipRouting.routedInr.Hybrid)}`
                  : ''
              }`;
              openRequestSheet(assignedBasket, {
                intent: 'SIP',
                amountInr: sipAmount,
                note: summary,
              });
            }}
          />
        </Card>
      </FadeInView>

      {allAlerts.length > 0 ? (
        <View style={{ gap: 8 }}>
          <Text style={styles.sectionTitle}>Portfolio Observations</Text>
          {allAlerts.map((alert) => (
            <Card
              key={alert.id}
              style={{
                backgroundColor:
                  alert.severity === 'warning' ? palette.warningSoft : palette.forestSoft,
                borderColor:
                  alert.severity === 'warning' ? '#EAD4B2' : '#D5E0D3',
              }}
            >
              <View style={styles.alertRow}>
                <AlertIcon
                  color={alert.severity === 'warning' ? palette.warning : palette.ink}
                />
                <View style={{ flex: 1 }}>
                  <Text style={styles.alertTitle}>{alert.title}</Text>
                  <Text style={styles.alertDetail}>{alert.detail}</Text>
                </View>
              </View>
            </Card>
          ))}
        </View>
      ) : null}

      <View style={styles.searchWrap}>
        <SearchIcon />
        <TextInput
          value={query}
          onChangeText={setQuery}
          placeholder="Search scheme, AMC, or folio"
          placeholderTextColor={palette.inkMuted}
          style={styles.searchInput}
        />
      </View>

      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.filterRow}
      >
        {FILTERS.map((f) => {
          const active = filter === f;
          return (
            <Pressable
              key={f}
              onPress={() => {
                if (f !== filter) {
                  Haptics.selectionAsync().catch(() => {});
                  setFilter(f);
                }
              }}
              style={[styles.filterChip, active && styles.filterChipActive]}
            >
              <Text style={[styles.filterText, active && styles.filterTextActive]}>
                {f}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>

      <View style={{ gap: 10 }}>
        {filteredHoldings.map((h, idx) => {
          const isExpanded = expandedHoldingId === h.id;
          return (
            <FadeInView
              key={`${filter}-${h.id}`}
              delay={Math.min(idx, 5) * 38}
              offsetY={8}
              duration={220}
            >
              <Pressable
                onPress={() => {
                  Haptics.selectionAsync().catch(() => {});
                  setExpandedHoldingId((prev) => (prev === h.id ? null : h.id));
                }}
              >
                <Card style={styles.holdingCard}>
                  <View style={styles.holdingTop}>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.holdingName}>{h.name}</Text>
                      <Text style={styles.holdingMeta}>
                        {h.amc} · Folio {h.folio}
                      </Text>
                    </View>
                    <View style={{ alignItems: 'flex-end' }}>
                      <Text style={styles.holdingVal}>{formatInr(h.currentValueInr)}</Text>
                      <Text style={styles.holdingWeight}>{formatPct(h.weightPct)}</Text>
                    </View>
                  </View>
                  <View style={styles.holdingTags}>
                    <Pill label={h.assetClass} tone="neutral" />
                    <Pill label={h.category} tone="bronze" />
                    <Text style={styles.unitsText}>
                      {h.units.toFixed(2)} units
                    </Text>
                    <ChevronRightIcon size={13} />
                  </View>
                  {isExpanded ? (
                    <View style={styles.holdingDetailBox}>
                      <View style={styles.detailRow}>
                        <Text style={styles.detailKey}>Folio</Text>
                        <Text style={styles.detailVal}>{h.folio}</Text>
                      </View>
                      <View style={styles.detailRow}>
                        <Text style={styles.detailKey}>AMC</Text>
                        <Text style={styles.detailVal}>{h.amc}</Text>
                      </View>
                      <View style={styles.detailRow}>
                        <Text style={styles.detailKey}>Category</Text>
                        <Text style={styles.detailVal}>{h.category}</Text>
                      </View>
                      <View style={styles.detailRow}>
                        <Text style={styles.detailKey}>Asset Class</Text>
                        <Text style={styles.detailVal}>{h.assetClass}</Text>
                      </View>
                      <View style={styles.detailRow}>
                        <Text style={styles.detailKey}>Portfolio Weight</Text>
                        <Text style={styles.detailVal}>{formatPct(h.weightPct)}</Text>
                      </View>
                    </View>
                  ) : null}
                </Card>
              </Pressable>
            </FadeInView>
          );
        })}

        {filteredHoldings.length === 0 ? (
          <Card>
            <Text style={styles.emptyText}>
              No schemes match your search or asset-class filter.
            </Text>
          </Card>
        ) : null}
      </View>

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
    paddingBottom: 30,
    gap: 12,
  },
  topHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
  },
  eyebrow: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
    marginTop: 2,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 28,
    letterSpacing: -0.8,
    color: palette.ink,
  },
  summaryCard: {
    gap: 14,
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  smallLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkMuted,
  },
  totalValue: {
    fontFamily: fonts.displayBold,
    fontSize: 26,
    letterSpacing: -0.8,
    color: palette.ink,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  allocSection: {
    gap: 10,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    paddingTop: 12,
  },
  subHeading: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12.5,
    color: palette.ink,
  },
  barRow: {
    gap: 4,
  },
  barTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  barLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.ink,
  },
  barNums: {
    fontFamily: fonts.sans,
    fontSize: 11,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  track: {
    height: 7,
    borderRadius: 99,
    backgroundColor: palette.surfaceMuted,
    overflow: 'hidden',
  },
  fill: {
    height: '100%',
    borderRadius: 99,
  },
  sectionTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 19,
    color: palette.ink,
  },
  alertRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
  },
  alertTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13,
    color: palette.ink,
  },
  alertDetail: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 17,
    color: palette.inkSecondary,
    marginTop: 2,
  },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.sm,
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  searchInput: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 13.5,
    color: palette.ink,
    padding: 0,
  },
  filterRow: {
    gap: 8,
    paddingVertical: 2,
  },
  filterChip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: radius.pill,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  filterChipActive: {
    backgroundColor: palette.ink,
    borderColor: palette.ink,
  },
  filterText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
  },
  filterTextActive: {
    color: palette.acid,
  },
  holdingCard: {
    padding: 14,
    gap: 10,
  },
  holdingTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 10,
  },
  holdingName: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
    lineHeight: 18,
  },
  holdingMeta: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    marginTop: 3,
  },
  holdingVal: {
    fontFamily: fonts.sansBold,
    fontSize: 14,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  holdingWeight: {
    fontFamily: fonts.monoMedium,
    fontSize: 11.5,
    color: palette.bronze,
    marginTop: 2,
    fontVariant: ['tabular-nums'],
  },
  holdingTags: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 6,
  },
  unitsText: {
    fontFamily: fonts.mono,
    fontSize: 10.5,
    color: palette.inkMuted,
    marginLeft: 'auto',
    fontVariant: ['tabular-nums'],
  },
  emptyText: {
    fontFamily: fonts.sans,
    fontSize: 13,
    color: palette.inkMuted,
    textAlign: 'center',
  },
  emptyHeader: {
    marginBottom: 4,
  },
  emptyStateCard: {
    gap: 10,
    padding: 20,
  },
  emptyTitle: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.6,
    color: palette.ink,
  },
  emptyCopy: {
    fontFamily: fonts.sans,
    fontSize: 13.5,
    lineHeight: 20,
    color: palette.inkSecondary,
  },
  sampleLink: {
    alignSelf: 'center',
    paddingVertical: 8,
  },
  sampleLinkText: {
    fontFamily: fonts.sansMedium,
    fontSize: 13,
    color: palette.inkSecondary,
    textDecorationLine: 'underline',
  },
  sipCard: {
    padding: 18,
    gap: 12,
  },
  sipHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  sipTitle: {
    fontFamily: fonts.displayBold,
    fontSize: 19,
    letterSpacing: -0.5,
    color: palette.surface,
  },
  sipPresets: {
    flexDirection: 'row',
    gap: 8,
  },
  sipPresetBtn: {
    flex: 1,
    paddingVertical: 8,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: '#344634',
    backgroundColor: '#213021',
    alignItems: 'center',
  },
  sipPresetActive: {
    backgroundColor: palette.acid,
    borderColor: palette.acid,
  },
  sipPresetText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: '#D4DAD2',
    fontVariant: ['tabular-nums'],
  },
  sipPresetTextActive: {
    color: palette.ink,
  },
  sipCompare: {
    flexDirection: 'row',
    backgroundColor: 'rgba(255,255,255,0.06)',
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.1)',
    padding: 12,
    gap: 12,
  },
  sipCol: {
    flex: 1,
    gap: 4,
  },
  sipDivider: {
    width: 1,
    backgroundColor: 'rgba(255,255,255,0.12)',
  },
  sipColLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: '#A9B5A8',
    marginBottom: 2,
  },
  sipRowVal: {
    fontFamily: fonts.sansBold,
    fontSize: 13.5,
    color: '#D4DAD2',
    fontVariant: ['tabular-nums'],
  },
  sipRowHighlight: {
    color: palette.surface,
  },
  sipReason: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    lineHeight: 18,
    color: '#DCE2DA',
  },
  sipSubNote: {
    fontFamily: fonts.sansMedium,
    fontSize: 11,
    color: '#A9B5A8',
  },
  mfcCard: {
    gap: 10,
  },
  mfcTop: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
  },
  mfcIconWrap: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: palette.surfaceMuted,
    alignItems: 'center',
    justifyContent: 'center',
  },
  mfcTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  mfcSub: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 17,
    color: palette.inkSecondary,
    marginTop: 2,
  },
  helpToggle: {
    alignSelf: 'flex-start',
    paddingVertical: 4,
  },
  helpToggleText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.ink,
  },
  casStepsBox: {
    backgroundColor: palette.surfaceMuted,
    borderRadius: radius.sm,
    borderWidth: 1,
    borderColor: palette.border,
    padding: 12,
    gap: 6,
  },
  casStepLine: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 17,
    color: palette.inkSecondary,
  },
  holdingDetailBox: {
    marginTop: 4,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: palette.border,
    gap: 5,
  },
  detailRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 10,
  },
  detailKey: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  detailVal: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
});
