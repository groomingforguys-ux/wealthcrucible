import React, { useMemo, useRef, useState } from 'react';
import {
  Animated,
  FlatList,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import {
  CollapsibleNavBar,
  DriftBar,
  IconChevronRight,
  IconLock,
  IconSearch,
  IconShield,
  MoneyText,
  PressScale,
  SegmentedControl,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { ActivityEvent, PortfolioHolding, SleeveType } from '../types';
import { formatINR, formatPct } from '../utils/format';
import { triggerImpactHaptic, triggerSelectionHaptic } from '../utils/haptics';

const SLEEVE_ORDER: SleeveType[] = [
  'Quality Equity',
  'Sovereign Gold',
  'Short Debt',
];

const SLEEVE_COLOR: Record<SleeveType, string> = {
  'Quality Equity': TOKENS.colors.darkCard,
  'Sovereign Gold': TOKENS.colors.amber,
  'Short Debt': TOKENS.colors.emerald,
};

const ACTIVITY_STATUS_TONE: Record<
  ActivityEvent['status'],
  'emerald' | 'neutral'
> = {
  Filled: 'emerald',
  Credited: 'emerald',
  Settled: 'neutral',
};

export const PortfolioScreen: React.FC = () => {
  const {
    portfolioSubTab,
    setPortfolioSubTab,
    holdings,
    activity,
    openStockDetailSheet,
    openStressTestSheet,
    openHealthCheckSheet,
    openImportCas,
    netWorthINR,
    outsideNetWorthINR,
    lastSyncedLabel,
    isDriftActionable,
    batchOrders,
    isRefreshing,
    refreshPortfolio,
  } = useWealth();

  const [selectedSleeve, setSelectedSleeve] = useState<SleeveType | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const scrollY = useRef(new Animated.Value(0)).current;

  const sleeveBreakdown = useMemo(() => {
    const totals: Record<SleeveType, number> = {
      'Quality Equity': 0,
      'Sovereign Gold': 0,
      'Short Debt': 0,
    };
    holdings.forEach((h) => {
      totals[h.sleeve] += h.actualWeightPct;
    });
    const sum =
      totals['Quality Equity'] +
      totals['Sovereign Gold'] +
      totals['Short Debt'];
    return SLEEVE_ORDER.map((sleeve) => {
      const raw = totals[sleeve];
      const pct = sum > 0 ? Math.round((raw / sum) * 100) : 0;
      return {
        sleeve,
        pct,
        color: SLEEVE_COLOR[sleeve],
      };
    });
  }, [holdings]);

  const filteredHoldings = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return holdings.filter((h) => {
      if (selectedSleeve && h.sleeve !== selectedSleeve) return false;
      if (!q) return true;
      return (
        h.ticker.toLowerCase().includes(q) ||
        h.name.toLowerCase().includes(q)
      );
    });
  }, [holdings, selectedSleeve, searchQuery]);

  const groupedActivity = useMemo(() => {
    const groups: { month: string; items: ActivityEvent[] }[] = [];
    const map = new Map<string, ActivityEvent[]>();
    activity.forEach((item) => {
      const existing = map.get(item.monthGroup);
      if (existing) {
        existing.push(item);
      } else {
        const list = [item];
        map.set(item.monthGroup, list);
        groups.push({ month: item.monthGroup, items: list });
      }
    });
    return groups;
  }, [activity]);

  const handleSelectSleeve = (sleeve: SleeveType | null) => {
    triggerSelectionHaptic();
    setSelectedSleeve((prev) => (prev === sleeve ? null : sleeve));
  };

  const renderHeader = () => (
    <View>
      <View style={styles.header}>
        <Text style={TYPOGRAPHY.screenTitle}>Portfolio</Text>
        <View style={styles.segmentWrap}>
          <SegmentedControl
            options={[
              { label: 'Holdings', value: 'holdings' },
              { label: 'Activity', value: 'activity' },
              { label: 'Orders', value: 'orders' },
            ]}
            value={portfolioSubTab}
            onChange={setPortfolioSubTab}
          />
        </View>
      </View>

      {portfolioSubTab === 'holdings' && (
        <View style={styles.body}>
          {/* Invesol-style Combined Net Worth + Vouch CAS Import */}
          <SurfaceCard padding={16} style={styles.netWorthSummaryCard}>
            <View style={styles.netWorthTopRow}>
              <View>
                <Text style={styles.netWorthEyebrow}>Total net worth (Sikka + external)</Text>
                <MoneyText amount={netWorthINR + outsideNetWorthINR} style={styles.netWorthTotal} />
                <Text style={styles.netWorthSub}>{lastSyncedLabel}</Text>
              </View>
              <Pressable
                onPress={openImportCas}
                accessibilityRole="button"
                accessibilityLabel="Add external accounts"
                style={styles.importBtn}
              >
                <Text style={styles.importBtnText}>+ Add external</Text>
              </Pressable>
            </View>
          </SurfaceCard>

          {/* Sleeve Allocation Bar & Filter Pills */}
          <SurfaceCard padding={16} style={styles.sleeveCard}>
            <View style={styles.sleeveHeaderRow}>
              <Text style={styles.sleeveHeading}>Sleeve Allocation</Text>
              <Text style={styles.sleeveCount}>
                {holdings.length} Direct Demat
              </Text>
            </View>

            <View style={styles.stackedBar}>
              {sleeveBreakdown.map((item, idx) => (
                <View
                  key={item.sleeve}
                  style={[
                    styles.stackedSegment,
                    {
                      flex: Math.max(item.pct, 1),
                      backgroundColor: item.color,
                      marginRight: idx < sleeveBreakdown.length - 1 ? 2 : 0,
                    },
                  ]}
                />
              ))}
            </View>

            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.legendRow}
              >
                <Pressable
                  onPress={() => handleSelectSleeve(null)}
                  style={({ pressed }) => [
                    styles.legendPill,
                    selectedSleeve === null && styles.legendPillActive,
                    pressed && styles.pressedScale,
                  ]}
                >
                  <Text
                    style={[
                      styles.legendLabel,
                      selectedSleeve === null && styles.legendLabelActive,
                    ]}
                  >
                    All
                  </Text>
                </Pressable>

                {sleeveBreakdown.map((item) => {
                  const isActive = selectedSleeve === item.sleeve;
                  return (
                    <Pressable
                      key={item.sleeve}
                      onPress={() => handleSelectSleeve(item.sleeve)}
                      style={({ pressed }) => [
                        styles.legendPill,
                        isActive && styles.legendPillActive,
                        pressed && styles.pressedScale,
                      ]}
                    >
                      <View
                        style={[
                          styles.legendDot,
                          { backgroundColor: item.color },
                        ]}
                      />
                      <Text
                        style={[
                          styles.legendLabel,
                          isActive && styles.legendLabelActive,
                        ]}
                      >
                        {item.sleeve} {item.pct}%
                      </Text>
                    </Pressable>
                  );
                })}
              </ScrollView>
            </SurfaceCard>

            {/* Search Input */}
            <View style={styles.searchWrap}>
              <IconSearch size={16} color={TOKENS.colors.textTertiary} />
              <TextInput
                value={searchQuery}
                onChangeText={setSearchQuery}
                placeholder={`Search ${holdings.length} holdings...`}
                placeholderTextColor={TOKENS.colors.textTertiary}
                style={styles.searchInput}
                autoCapitalize="characters"
                autoCorrect={false}
                clearButtonMode="while-editing"
                returnKeyType="search"
              />
              {searchQuery.length > 0 && (
                <Pressable
                  onPress={() => setSearchQuery('')}
                  hitSlop={8}
                  style={styles.clearBtn}
                >
                  <Text style={styles.clearText}>Clear</Text>
                </Pressable>
              )}
            </View>
          </View>
      )}
    </View>
  );

  const renderEmpty = () => (
    <View style={styles.body}>
      <SurfaceCard padding={24} style={styles.emptyCard}>
        <Text style={styles.emptyTitle}>No matching holdings</Text>
        <Text style={styles.emptySubtitle}>
          Try clearing your search or switching back to all sleeves.
        </Text>
        <PressScale
          onPress={() => {
            triggerSelectionHaptic();
            setSearchQuery('');
            setSelectedSleeve(null);
          }}
          style={styles.resetBtn}
        >
          <Text style={styles.resetBtnText}>Reset Filters</Text>
        </PressScale>
      </SurfaceCard>
    </View>
  );

  const renderFooter = () => (
    <View style={styles.footerWrap}>
      <PressScale
        onPress={() => {
          triggerSelectionHaptic();
          openHealthCheckSheet();
        }}
      >
        <SurfaceCard padding={16} style={styles.healthCard}>
          <View style={styles.healthTopRow}>
            <Text style={styles.healthEyebrow}>
              Portfolio health · {isDriftActionable ? '92' : '98'} / 100
            </Text>
            <IconChevronRight size={16} color={TOKENS.colors.emerald} />
          </View>
          <Text style={styles.healthTitle}>+4.2% alpha vs Nifty 50 · 0 fund overlap</Text>
          <Text style={styles.healthSub}>
            Tap to inspect concentration, benchmark & fee-drag audit
          </Text>
        </SurfaceCard>
      </PressScale>

      <PressScale
        onPress={() => {
          triggerImpactHaptic('light');
          openStressTestSheet();
        }}
      >
        <SurfaceCard variant="dark" padding={18} style={styles.stressCard}>
          <View style={styles.stressTopRow}>
            <View style={styles.stressTag}>
              <IconShield size={13} color={TOKENS.colors.chartreuse} />
              <Text style={styles.stressTagText}>4 Shock Scenarios</Text>
            </View>
            <IconChevronRight size={18} color={TOKENS.colors.chartreuse} />
          </View>
          <Text style={styles.stressTitle}>Macro Stress Test Lab</Text>
          <Text style={styles.stressSubtitle}>
            Test your portfolio against market shocks
          </Text>
        </SurfaceCard>
      </PressScale>

      <Pressable
        onPress={() => triggerImpactHaptic('light')}
        style={styles.exportStatementBtn}
      >
        <Text style={styles.exportStatementText}>
          Download Holdings Statement (PDF)
        </Text>
      </Pressable>
    </View>
  );

  if (portfolioSubTab === 'holdings') {
    return (
      <View style={styles.screen}>
        <CollapsibleNavBar scrollY={scrollY} title="Portfolio" />
        <Animated.FlatList
          data={filteredHoldings}
          keyExtractor={(item) => item.ticker}
          ListHeaderComponent={renderHeader}
          ListEmptyComponent={renderEmpty}
          ListFooterComponent={renderFooter}
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
          keyboardShouldPersistTaps="handled"
          scrollEventThrottle={16}
          onScroll={Animated.event(
            [{ nativeEvent: { contentOffset: { y: scrollY } } }],
            { useNativeDriver: true }
          )}
          refreshControl={
            <RefreshControl
              refreshing={isRefreshing}
              onRefresh={() => {
                triggerImpactHaptic('light');
                refreshPortfolio();
              }}
              tintColor={TOKENS.colors.darkCard}
            />
          }
          renderItem={({ item, index }) => (
            <View
              style={[
                styles.holdingRowOuter,
                index === 0 && styles.holdingRowOuterFirst,
                index === filteredHoldings.length - 1 && styles.holdingRowOuterLast,
              ]}
            >
              <HoldingRow
                holding={item}
                isLast={index === filteredHoldings.length - 1}
                onPress={() => {
                  triggerSelectionHaptic();
                  openStockDetailSheet(item.ticker);
                }}
              />
            </View>
          )}
        />
      </View>
    );
  }

  return (
    <View style={styles.screen}>
      <CollapsibleNavBar scrollY={scrollY} title="Portfolio" />
      <Animated.ScrollView
        style={styles.scroll}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
        scrollEventThrottle={16}
        onScroll={Animated.event(
          [{ nativeEvent: { contentOffset: { y: scrollY } } }],
          { useNativeDriver: true }
        )}
        refreshControl={
          <RefreshControl
            refreshing={isRefreshing}
            onRefresh={() => {
              triggerImpactHaptic('light');
              refreshPortfolio();
            }}
            tintColor={TOKENS.colors.darkCard}
          />
        }
      >
        {renderHeader()}
        {portfolioSubTab === 'orders' ? (
          <View style={styles.body}>
            {batchOrders.map((ord) => (
              <SurfaceCard key={ord.id} padding={16} style={styles.orderCard}>
                <View style={styles.orderTopRow}>
                  <View style={styles.orderTitleWrap}>
                    <Text style={styles.orderTitle}>{ord.title}</Text>
                    <Text style={styles.orderMeta}>
                      {ord.dateLabel} · {ord.broker} · {ord.filledCount}/{ord.legsCount} legs
                    </Text>
                  </View>
                  <StatusPill
                    label={ord.status}
                    tone={ord.status === 'Filled' ? 'emerald' : 'amber'}
                  />
                </View>

                <View style={styles.orderValueRow}>
                  <Text style={styles.orderValLabel}>Gross Executed Value</Text>
                  <MoneyText amount={ord.totalValueINR} style={styles.orderValAmt} />
                </View>

                <View style={styles.orderStepsRow}>
                  {ord.steps.map((st, sIdx) => (
                    <View key={st.label} style={styles.orderStepItem}>
                      <View
                        style={[
                          styles.orderStepBar,
                          st.done && styles.orderStepBarDone,
                        ]}
                      />
                      <Text
                        style={[
                          styles.orderStepLabel,
                          st.done && styles.orderStepLabelDone,
                        ]}
                      >
                        {sIdx + 1}. {st.label}
                      </Text>
                    </View>
                  ))}
                </View>
              </SurfaceCard>
            ))}
          </View>
        ) : (
        <View style={styles.body}>
          {groupedActivity.map((group) => (
            <View key={group.month} style={styles.monthSection}>
              <Text style={styles.monthHeader}>{group.month}</Text>
              <SurfaceCard padding={0} style={styles.listCard}>
                {group.items.map((item, idx) => (
                  <View
                    key={item.id}
                    style={[
                      styles.activityRow,
                      idx < group.items.length - 1 && styles.rowDivider,
                    ]}
                  >
                    <View style={styles.activityLeft}>
                      <Text style={styles.activityTitle} numberOfLines={1}>
                        {item.title}
                      </Text>
                      <Text style={styles.activitySubtitle} numberOfLines={1}>
                        {item.subtitle}
                      </Text>
                      <Text style={styles.activityDate}>{item.dateLabel}</Text>
                    </View>
                    <View style={styles.activityRight}>
                      {typeof item.amountINR === 'number' && (
                        <MoneyText
                          amount={item.amountINR}
                          style={styles.activityAmount}
                        />
                      )}
                      <StatusPill
                        label={item.status}
                        tone={ACTIVITY_STATUS_TONE[item.status]}
                      />
                    </View>
                  </View>
                ))}
              </SurfaceCard>
            </View>
          ))}
        </View>
        )}
      </Animated.ScrollView>
    </View>
  );
};

interface HoldingRowProps {
  holding: PortfolioHolding;
  isLast: boolean;
  onPress: () => void;
}

const HoldingRow: React.FC<HoldingRowProps> = ({
  holding,
  isLast,
  onPress,
}) => {
  const currentValue = holding.shares * holding.currentPrice;
  const investedValue = holding.shares * holding.avgBuyPrice;
  const returnPct =
    investedValue > 0
      ? ((currentValue - investedValue) / investedValue) * 100
      : 0;
  const isPositive = returnPct >= 0;

  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [
        styles.holdingRow,
        !isLast && styles.rowDivider,
        pressed && styles.rowPressed,
      ]}
    >
      <View style={styles.holdingTop}>
        <View style={styles.holdingLeft}>
          <View style={styles.tickerRow}>
            <Text style={styles.tickerText}>{holding.ticker}</Text>
            {holding.lockedOut && (
              <IconLock size={12} color={TOKENS.colors.textTertiary} />
            )}
          </View>
          <Text style={styles.nameText} numberOfLines={1}>
            {holding.name}
          </Text>
          <Text style={styles.sharesSubline}>
            {holding.shares.toLocaleString('en-IN')} sh · Avg{' '}
            {formatINR(holding.avgBuyPrice)}
          </Text>
        </View>

        <View style={styles.holdingRight}>
          <MoneyText amount={currentValue} style={styles.valueText} />
          <Text
            style={[
              styles.returnText,
              {
                color: isPositive ? TOKENS.colors.emerald : TOKENS.colors.red,
              },
            ]}
          >
            {formatPct(returnPct)}
          </Text>
        </View>
      </View>

      <DriftBar
        targetPct={holding.targetWeightPct}
        actualPct={holding.actualWeightPct}
      />
    </Pressable>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
  },
  scroll: {
    flex: 1,
  },
  scrollContent: {
    paddingHorizontal: TOKENS.spacing.screen,
    paddingTop: 16,
    paddingBottom: 32,
  },
  header: {
    marginBottom: 18,
  },
  segmentWrap: {
    marginTop: 14,
  },
  body: {
    gap: 14,
  },
  sleeveCard: {
    gap: 12,
  },
  netWorthSummaryCard: {
    gap: 6,
  },
  netWorthTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
  },
  netWorthEyebrow: {
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.8,
    color: TOKENS.colors.textSecondary,
  },
  netWorthTotal: {
    fontSize: 22,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    marginTop: 2,
  },
  netWorthSub: {
    fontSize: 11,
    color: TOKENS.colors.emerald,
    marginTop: 2,
  },
  importBtn: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 10,
    backgroundColor: TOKENS.colors.darkCard,
  },
  importBtnText: {
    fontSize: 12,
    fontWeight: '700',
    color: TOKENS.colors.chartreuse,
  },
  exportStatementBtn: {
    minHeight: 44,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    backgroundColor: TOKENS.colors.card,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 14,
  },
  exportStatementText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  sleeveHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  sleeveHeading: {
    ...TYPOGRAPHY.cardTitle,
  },
  sleeveCount: {
    ...TYPOGRAPHY.sublabel,
    ...TABULAR_NUMS,
  },
  stackedBar: {
    height: 8,
    borderRadius: TOKENS.radius.pill,
    overflow: 'hidden',
    flexDirection: 'row',
    backgroundColor: TOKENS.colors.groupedFill,
  },
  stackedSegment: {
    height: '100%',
  },
  legendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingVertical: 2,
  },
  legendPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 11,
    paddingVertical: 6,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  legendPillActive: {
    backgroundColor: TOKENS.colors.darkCard,
  },
  legendDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
  },
  legendLabel: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  legendLabelActive: {
    color: TOKENS.colors.textInverse,
  },
  searchWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: TOKENS.colors.card,
    borderRadius: TOKENS.radius.pill,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    paddingHorizontal: 14,
    height: 44,
    gap: 10,
  },
  searchInput: {
    flex: 1,
    fontSize: 14,
    color: TOKENS.colors.textPrimary,
    paddingVertical: 0,
  },
  clearBtn: {
    paddingHorizontal: 6,
    paddingVertical: 4,
  },
  clearText: {
    fontSize: 12,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
  },
  listCard: {
    overflow: 'hidden',
  },
  holdingRow: {
    paddingHorizontal: 16,
    paddingVertical: 14,
    backgroundColor: TOKENS.colors.card,
  },
  rowPressed: {
    backgroundColor: TOKENS.colors.groupedFill,
  },
  rowDivider: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  holdingTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: 12,
  },
  holdingLeft: {
    flex: 1,
    minWidth: 0,
  },
  tickerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  tickerText: {
    fontSize: 15,
    fontWeight: '700',
    letterSpacing: -0.2,
    color: TOKENS.colors.textPrimary,
  },
  nameText: {
    marginTop: 2,
    fontSize: 13,
    fontWeight: '400',
    color: TOKENS.colors.textSecondary,
  },
  sharesSubline: {
    marginTop: 4,
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  holdingRight: {
    alignItems: 'flex-end',
  },
  valueText: {
    fontSize: 15,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  returnText: {
    marginTop: 3,
    fontSize: 13,
    fontWeight: '600',
    ...TABULAR_NUMS,
  },
  emptyCard: {
    alignItems: 'center',
    gap: 8,
  },
  emptyTitle: {
    ...TYPOGRAPHY.cardTitle,
  },
  emptySubtitle: {
    ...TYPOGRAPHY.sublabel,
    textAlign: 'center',
  },
  resetBtn: {
    marginTop: 6,
    paddingHorizontal: 16,
    paddingVertical: 9,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  resetBtnText: {
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  stressCard: {
    marginTop: 4,
    gap: 6,
  },
  stressTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  stressTag: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    backgroundColor: 'rgba(184, 233, 112, 0.14)',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: TOKENS.radius.pill,
  },
  stressTagText: {
    fontSize: 11,
    fontWeight: '600',
    color: TOKENS.colors.chartreuse,
    ...TABULAR_NUMS,
  },
  stressTitle: {
    fontSize: 18,
    fontWeight: '700',
    letterSpacing: -0.4,
    color: TOKENS.colors.textInverse,
  },
  stressSubtitle: {
    fontSize: 13,
    color: TOKENS.colors.textInverseMuted,
  },
  monthSection: {
    gap: 10,
    marginBottom: 6,
  },
  monthHeader: {
    ...TYPOGRAPHY.sectionTitle,
    paddingHorizontal: 2,
  },
  activityRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 14,
    gap: 12,
  },
  activityLeft: {
    flex: 1,
    minWidth: 0,
    gap: 3,
  },
  activityTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  activitySubtitle: {
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  activityDate: {
    marginTop: 2,
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  activityRight: {
    alignItems: 'flex-end',
    gap: 6,
  },
  activityAmount: {
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  pressedScale: {
    transform: [{ scale: 0.98 }],
  },
  footerWrap: {
    paddingHorizontal: TOKENS.spacing.screen,
    marginTop: 14,
    gap: 12,
  },
  healthCard: {
    backgroundColor: TOKENS.colors.emeraldSoft,
    borderColor: 'rgba(11, 138, 94, 0.18)',
  },
  healthTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  healthEyebrow: {
    fontSize: 10.5,
    fontWeight: '700',
    letterSpacing: 0.7,
    color: TOKENS.colors.emerald,
    ...TABULAR_NUMS,
  },
  healthTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  healthSub: {
    marginTop: 2,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  orderCard: {
    marginBottom: 12,
    gap: 12,
  },
  orderTopRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 10,
  },
  orderTitleWrap: {
    flex: 1,
  },
  orderTitle: {
    fontSize: 14.5,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
  },
  orderMeta: {
    marginTop: 2,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  orderValueRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 9,
  },
  orderValLabel: {
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  orderValAmt: {
    fontSize: 14,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  orderStepsRow: {
    flexDirection: 'row',
    gap: 8,
  },
  orderStepItem: {
    flex: 1,
    gap: 5,
  },
  orderStepBar: {
    height: 4,
    borderRadius: 2,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  orderStepBarDone: {
    backgroundColor: TOKENS.colors.emerald,
  },
  orderStepLabel: {
    fontSize: 10.5,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    ...TABULAR_NUMS,
  },
  orderStepLabelDone: {
    color: TOKENS.colors.emerald,
    fontWeight: '600',
  },
  holdingRowOuter: {
    marginHorizontal: TOKENS.spacing.screen,
    backgroundColor: TOKENS.colors.card,
    borderLeftWidth: 1,
    borderRightWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
  },
  holdingRowOuterFirst: {
    borderTopLeftRadius: TOKENS.radius.card,
    borderTopRightRadius: TOKENS.radius.card,
    borderTopWidth: 1,
    marginTop: 14,
  },
  holdingRowOuterLast: {
    borderBottomLeftRadius: TOKENS.radius.card,
    borderBottomRightRadius: TOKENS.radius.card,
    borderBottomWidth: 1,
  },
});
