import React, { useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { useMfd } from '../context/MfdContext';
import { MFD_BASKETS, MFD_ROLE_LABEL } from '../lib/mfdConfig';
import { STAGGER_MS } from '../lib/motion';
import { fonts, palette, radius } from '../theme/tokens';
import type { BasketId } from '../types';
import { LockIcon } from '../components/Icons';
import { AppButton, Card, Pill } from '../components/Primitives';
import { AnimatedBar, FadeInView } from '../components/Motion';

export const BasketsScreen: React.FC = () => {
  const { assignedBasket, openRequestSheet, session } = useMfd();
  const [selectedId, setSelectedId] = useState<BasketId>(assignedBasket.id);
  const schemesUnlocked = Boolean(session?.isOnboardedClient);

  const basket = MFD_BASKETS.find((b) => b.id === selectedId) || MFD_BASKETS[1];
  const isAssigned = basket.id === assignedBasket.id;

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View>
        <Text style={styles.title}>Mutual Fund Baskets</Text>
        <Text style={styles.subtitle}>
          Regular Growth plans · ₹0 client fee
        </Text>
      </View>

      <View style={styles.selectorRow}>
        {MFD_BASKETS.map((b) => {
          const active = b.id === selectedId;
          return (
            <Pressable
              key={b.id}
              onPress={() => {
                if (b.id !== selectedId) {
                  Haptics.selectionAsync().catch(() => {});
                  setSelectedId(b.id);
                }
              }}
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

      <FadeInView key={basket.id} duration={240} offsetY={8}>
        <Card dark={isAssigned} style={styles.summaryCard}>
          <View style={styles.badgeRow}>
            <Pill
              label={basket.planLabel}
              tone={isAssigned ? 'acid' : 'bronze'}
            />
            {isAssigned ? <Pill label="Your match" tone="success" /> : null}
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
            {basket.allocation.map((a, idx) => (
              <View key={a.label} style={styles.allocRow}>
                <View style={styles.allocTop}>
                  <Text style={[styles.allocLabel, isAssigned && { color: palette.surface }]}>
                    {a.label}
                  </Text>
                  <Text style={[styles.allocPct, isAssigned && { color: palette.acid }]}>
                    {a.pct}%
                  </Text>
                </View>
                <AnimatedBar
                  pct={a.pct}
                  color={isAssigned ? palette.acid : palette.bronze}
                  trackColor={isAssigned ? '#2B3B2B' : palette.surfaceMuted}
                  height={7}
                  delay={idx * STAGGER_MS}
                />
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
      </FadeInView>

      <View style={styles.listHeader}>
        <Text style={styles.sectionTitle}>Basket Schemes</Text>
        <Text style={styles.sectionCount}>{basket.schemes.length} Regular Growth MFs</Text>
      </View>

      {basket.schemes.map((scheme, idx) => (
        <FadeInView
          key={`${basket.id}-${scheme.name}`}
          delay={Math.min(idx, 5) * 40}
          offsetY={8}
          duration={220}
        >
          <Card style={styles.schemeCard}>
            <View style={styles.schemeTop}>
              <View style={{ flex: 1, gap: 5 }}>
                <Text style={styles.schemeName}>
                  {schemesUnlocked ? scheme.name : scheme.category}
                </Text>
                {schemesUnlocked ? (
                  <Text style={styles.schemeCat}>
                    {scheme.category} · {scheme.role}
                  </Text>
                ) : (
                  <View style={styles.lockedRow}>
                    <LockIcon size={12} color={palette.inkMuted} />
                    <View style={styles.blurBar} />
                    <View style={styles.blurBarShort} />
                  </View>
                )}
              </View>
              <View style={styles.weightBadge}>
                <Text style={styles.weightText}>{scheme.weightPct}%</Text>
              </View>
            </View>
          </Card>
        </FadeInView>
      ))}

      {!schemesUnlocked ? (
        <Text style={styles.unlockNote}>
          Exact Regular Growth schemes unlock after your onboarding call &amp; KYC.
        </Text>
      ) : null}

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
    fontFamily: fonts.displayBold,
    fontSize: 28,
    letterSpacing: -0.8,
    color: palette.ink,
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
    fontFamily: fonts.displayBold,
    fontSize: 24,
    letterSpacing: -0.6,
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
  lockedRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  blurBar: {
    height: 8,
    width: 118,
    borderRadius: 4,
    backgroundColor: palette.surfaceMuted,
  },
  blurBarShort: {
    height: 8,
    width: 48,
    borderRadius: 4,
    backgroundColor: palette.border,
  },
  unlockNote: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16,
    color: palette.inkSecondary,
    marginTop: 2,
  },
});
