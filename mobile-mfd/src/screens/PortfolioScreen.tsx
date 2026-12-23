import React, { useMemo, useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useMfd } from '../context/MfdContext';
import { formatInr, formatPct, formatSignedPct } from '../lib/format';
import { fonts, palette, radius } from '../theme/tokens';
import type { AssetClass } from '../types';
import { AlertIcon, SearchIcon, UploadIcon } from '../components/Icons';
import { AppButton, Card, Pill } from '../components/Primitives';

const FILTERS: Array<'All' | AssetClass> = ['All', 'Equity', 'Debt', 'Hybrid', 'Arbitrage'];

export const PortfolioScreen: React.FC = () => {
  const {
    portfolio,
    assignedBasket,
    setCasModalOpen,
    resetToDemoPortfolio,
  } = useMfd();

  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState<'All' | AssetClass>('All');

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
  }, [portfolio.holdings, query, filter]);

  const allAlerts = [...portfolio.concentrationAlerts, ...portfolio.duplicateFolioAlerts];

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.topHeader}>
        <View style={{ flex: 1 }}>
          <Text style={styles.eyebrow}>
            {portfolio.source === 'cas' ? 'UPLOADED CAS STATEMENT' : 'SAMPLE PORTFOLIO'}
          </Text>
          <Text style={styles.title}>Mutual Fund Holdings</Text>
        </View>
        <AppButton
          label="Upload CAS"
          variant="acid"
          icon={<UploadIcon size={15} color={palette.ink} />}
          onPress={() => setCasModalOpen(true)}
          style={{ minHeight: 40, paddingHorizontal: 12 }}
        />
      </View>

      <Card style={styles.summaryCard}>
        <View style={styles.summaryRow}>
          <View>
            <Text style={styles.smallLabel}>TOTAL VALUE</Text>
            <Text style={styles.totalValue}>{formatInr(portfolio.totalValueInr)}</Text>
          </View>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={styles.smallLabel}>SCHEMES</Text>
            <Text style={styles.totalValue}>{portfolio.schemeCount}</Text>
          </View>
        </View>

        <View style={styles.allocSection}>
          <Text style={styles.subHeading}>
            Allocation vs {assignedBasket.name} Target
          </Text>
          {(['Equity', 'Debt', 'Hybrid', 'Arbitrage'] as AssetClass[]).map((cls) => {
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
                <View style={styles.track}>
                  <View
                    style={[
                      styles.fill,
                      {
                        width: `${Math.min(100, Math.max(0, actual))}%`,
                        backgroundColor:
                          cls === 'Equity'
                            ? palette.ink
                            : cls === 'Debt'
                            ? palette.bronze
                            : cls === 'Hybrid'
                            ? '#5B7059'
                            : '#8A9889',
                      },
                    ]}
                  />
                </View>
              </View>
            );
          })}
        </View>
      </Card>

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
              onPress={() => setFilter(f)}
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
        {filteredHoldings.map((h) => (
          <Card key={h.id} style={styles.holdingCard}>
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
            </View>
          </Card>
        ))}

        {filteredHoldings.length === 0 ? (
          <Card>
            <Text style={styles.emptyText}>
              No schemes match your search or asset-class filter.
            </Text>
          </Card>
        ) : null}
      </View>

      {portfolio.source === 'cas' ? (
        <AppButton
          label="Switch Back to Sample Demo Portfolio"
          variant="outline"
          onPress={resetToDemoPortfolio}
        />
      ) : null}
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
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.7,
    color: palette.bronze,
  },
  title: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 26,
    color: palette.ink,
    marginTop: 2,
  },
  summaryCard: {
    gap: 14,
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  smallLabel: {
    fontFamily: fonts.monoMedium,
    fontSize: 10,
    letterSpacing: 0.6,
    color: palette.inkMuted,
  },
  totalValue: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 26,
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
});
