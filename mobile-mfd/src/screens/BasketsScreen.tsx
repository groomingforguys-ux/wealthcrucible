import React, { useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useMfd } from '../context/MfdContext';
import { MFD_BASKETS, MFD_ROLE_LABEL } from '../lib/mfdConfig';
import { fonts, palette, radius } from '../theme/tokens';
import type { BasketId } from '../types';
import { AppButton, Card, Pill } from '../components/Primitives';

export const BasketsScreen: React.FC = () => {
  const { assignedBasket, openRequestSheet } = useMfd();
  const [selectedId, setSelectedId] = useState<BasketId>(assignedBasket.id);

  const basket = MFD_BASKETS.find((b) => b.id === selectedId) || MFD_BASKETS[1];
  const isAssigned = basket.id === assignedBasket.id;

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View>
        <Text style={styles.eyebrow}>CURATED REGULAR GROWTH</Text>
        <Text style={styles.title}>Mutual Fund Baskets</Text>
        <Text style={styles.subtitle}>
          Three risk-aligned model baskets distributed under {MFD_ROLE_LABEL}.
        </Text>
      </View>

      <View style={styles.selectorRow}>
        {MFD_BASKETS.map((b) => {
          const active = b.id === selectedId;
          return (
            <Pressable
              key={b.id}
              onPress={() => setSelectedId(b.id)}
              style={[styles.selectorChip, active && styles.selectorChipActive]}
            >
              <Text
                style={[
                  styles.selectorText,
                  active && styles.selectorTextActive,
                ]}
              >
                {b.name}
              </Text>
            </Pressable>
          );
        })}
      </View>

      <Card dark={isAssigned} style={styles.summaryCard}>
        <View style={styles.badgeRow}>
          <Pill
            label={basket.planLabel}
            tone={isAssigned ? 'acid' : 'bronze'}
          />
          {isAssigned ? <Pill label="ASSIGNED TO YOU" tone="success" /> : null}
        </View>
        <Text style={[styles.basketTitle, isAssigned && { color: palette.surface }]}>
          {basket.name} Basket
        </Text>
        <Text style={[styles.basketMeta, isAssigned && { color: '#C8D0C7' }]}>
          {basket.riskProfile} · {basket.horizon} · {basket.rebalanceCadence}
        </Text>
        <Text style={[styles.basketDesc, isAssigned && { color: '#DDE3DC' }]}>
          {basket.description}
        </Text>

        <View style={styles.allocBlock}>
          {basket.allocation.map((a) => (
            <View key={a.label} style={styles.allocRow}>
              <View style={styles.allocTop}>
                <Text style={[styles.allocLabel, isAssigned && { color: palette.surface }]}>
                  {a.label}
                </Text>
                <Text style={[styles.allocPct, isAssigned && { color: palette.acid }]}>
                  {a.pct}%
                </Text>
              </View>
              <View style={[styles.track, isAssigned && { backgroundColor: '#2B3B2B' }]}>
                <View
                  style={[
                    styles.fill,
                    {
                      width: `${a.pct}%`,
                      backgroundColor: isAssigned ? palette.acid : palette.bronze,
                    },
                  ]}
                />
              </View>
            </View>
          ))}
        </View>

        <AppButton
          label="Request SIP / Lumpsum / Rebalance"
          variant={isAssigned ? 'acid' : 'primary'}
          onPress={() => openRequestSheet(basket)}
          style={{ marginTop: 14 }}
        />
      </Card>

      <View style={styles.listHeader}>
        <Text style={styles.sectionTitle}>Basket Schemes</Text>
        <Text style={styles.sectionCount}>{basket.schemes.length} Regular Growth MFs</Text>
      </View>

      {basket.schemes.map((scheme) => (
        <Card key={scheme.name} style={styles.schemeCard}>
          <View style={styles.schemeTop}>
            <View style={{ flex: 1 }}>
              <Text style={styles.schemeName}>{scheme.name}</Text>
              <Text style={styles.schemeCat}>
                {scheme.category} · {scheme.role}
              </Text>
            </View>
            <View style={styles.weightBadge}>
              <Text style={styles.weightText}>{scheme.weightPct}%</Text>
            </View>
          </View>
        </Card>
      ))}

      <Text style={styles.disclaimer}>
        Mutual fund investments are subject to market risks. Read all scheme
        related documents carefully. Past performance is not indicative of
        future returns.
      </Text>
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
  eyebrow: {
    fontFamily: fonts.monoMedium,
    fontSize: 10.5,
    letterSpacing: 0.8,
    color: palette.bronze,
  },
  title: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 28,
    color: palette.ink,
    marginTop: 2,
  },
  subtitle: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
    marginTop: 2,
  },
  selectorRow: {
    flexDirection: 'row',
    backgroundColor: palette.surfaceMuted,
    padding: 4,
    borderRadius: radius.sm,
    gap: 4,
  },
  selectorChip: {
    flex: 1,
    paddingVertical: 9,
    borderRadius: radius.xs,
    alignItems: 'center',
  },
  selectorChipActive: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  selectorText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12.5,
    color: palette.inkSecondary,
  },
  selectorTextActive: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
  },
  summaryCard: {
    padding: 18,
    gap: 8,
  },
  badgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    flexWrap: 'wrap',
  },
  basketTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 24,
    color: palette.ink,
    marginTop: 4,
  },
  basketMeta: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.inkSecondary,
  },
  basketDesc: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
    marginTop: 2,
  },
  allocBlock: {
    gap: 10,
    marginTop: 10,
  },
  allocRow: {
    gap: 4,
  },
  allocTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 8,
  },
  allocLabel: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: palette.ink,
    flex: 1,
  },
  allocPct: {
    fontFamily: fonts.monoMedium,
    fontSize: 12,
    color: palette.ink,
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
  listHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'baseline',
    marginTop: 4,
  },
  sectionTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 20,
    color: palette.ink,
  },
  sectionCount: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  schemeCard: {
    padding: 14,
  },
  schemeTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
  },
  schemeName: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
    lineHeight: 18,
  },
  schemeCat: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
    marginTop: 3,
  },
  weightBadge: {
    backgroundColor: palette.forestSoft,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: radius.xs,
  },
  weightText: {
    fontFamily: fonts.monoMedium,
    fontSize: 13,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  disclaimer: {
    fontFamily: fonts.sans,
    fontSize: 11,
    lineHeight: 16,
    color: palette.inkMuted,
    marginTop: 4,
  },
});
