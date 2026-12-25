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
import { formatInr } from '../lib/format';
import { MFD_BASKETS } from '../lib/mfdConfig';
import { fonts, palette, radius } from '../theme/tokens';
import type { BasketId, BasketScheme } from '../types';
import { ChevronRightIcon, LockIcon } from '../components/Icons';
import { AppButton, Card, Pill } from '../components/Primitives';
import { AnimatedBar, FadeInView } from '../components/Motion';
import { BasketCompareSheet } from '../sheets/BasketCompareSheet';
import { SleeveDetailSheet } from '../sheets/SleeveDetailSheet';

const SIP_PRESETS = [10000, 25000, 50000, 100000];

export const BasketsScreen: React.FC = () => {
  const { assignedBasket, riskProfile, openRequestSheet, session } = useMfd();
  const [selectedId, setSelectedId] = useState<BasketId>(assignedBasket.id);
  const [sipPreview, setSipPreview] = useState<number>(
    riskProfile.sipInr && riskProfile.sipInr >= 5000 ? riskProfile.sipInr : 25000
  );
  const [compareOpen, setCompareOpen] = useState(false);
  const [activeScheme, setActiveScheme] = useState<BasketScheme | null>(null);

  const schemesUnlocked = Boolean(session?.isOnboardedClient);
  const basket = MFD_BASKETS.find((b) => b.id === selectedId) || MFD_BASKETS[1];
  const isAssigned = basket.id === assignedBasket.id;
  const maxWeight = Math.max(...basket.schemes.map((s) => s.weightPct), 1);

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <View style={styles.headerRow}>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>Mutual Fund Baskets</Text>
          <Text style={styles.subtitle}>
            Regular Growth plans · ₹0 client fee
          </Text>
        </View>
        <Pressable
          onPress={() => {
            Haptics.selectionAsync().catch(() => {});
            setCompareOpen(true);
          }}
          style={styles.comparePill}
        >
          <Text style={styles.comparePillText}>Compare all 3</Text>
        </Pressable>
      </View>

      {/* 3-basket segmented selector with Electric Lime dot on matched basket */}
      <View style={styles.selectorRow}>
        {MFD_BASKETS.map((b) => {
          const active = b.id === selectedId;
          const isMatch = b.id === assignedBasket.id;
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
              <View style={styles.selectorInner}>
                {isMatch ? <View style={styles.matchDot} /> : null}
                <Text
                  style={[
                    styles.selectorText,
                    active && styles.selectorTextActive,
                  ]}
                >
                  {b.name}
                </Text>
              </View>
            </Pressable>
          );
        })}
      </View>

      {/* Summary Card */}
      <FadeInView key={basket.id} duration={220} offsetY={8}>
        <Card dark={isAssigned} style={styles.summaryCard}>
          {isAssigned ? <Pill label="Your match" tone="acid" /> : null}
          <Text
            style={[styles.basketTitle, isAssigned && { color: palette.surface }]}
          >
            {basket.name} Basket
          </Text>
          <Text
            style={[styles.basketDesc, isAssigned && { color: '#DCE3DC' }]}
            numberOfLines={2}
          >
            {basket.description}
          </Text>

          <View
            style={[
              styles.factStrip,
              {
                borderColor: isAssigned
                  ? 'rgba(255,255,255,0.12)'
                  : palette.border,
              },
            ]}
          >
            <View style={styles.factCol}>
              <Text
                style={[styles.factLabel, isAssigned && { color: '#A5B0A4' }]}
              >
                Horizon
              </Text>
              <Text
                style={[styles.factValue, isAssigned && { color: palette.bg }]}
              >
                {basket.horizon}
              </Text>
            </View>
            <View style={styles.factCol}>
              <Text
                style={[styles.factLabel, isAssigned && { color: '#A5B0A4' }]}
              >
                Risk
              </Text>
              <Text
                style={[styles.factValue, isAssigned && { color: palette.bg }]}
              >
                {basket.riskProfile}
              </Text>
            </View>
            <View style={styles.factCol}>
              <Text
                style={[styles.factLabel, isAssigned && { color: '#A5B0A4' }]}
              >
                Rebalance
              </Text>
              <Text
                style={[styles.factValue, isAssigned && { color: palette.bg }]}
              >
                {basket.rebalanceCadence.replace(' drift review', '')}
              </Text>
            </View>
          </View>

          <AppButton
            label={`Start Investing in ${basket.name}`}
            variant={isAssigned ? 'acid' : 'primary'}
            onPress={() =>
              openRequestSheet(basket, {
                intent: 'SIP',
                sipAmountInr: sipPreview,
              })
            }
          />
        </Card>
      </FadeInView>

      {/* Compact SIP Preview Strip */}
      <View style={styles.sipStripWrap}>
        <Text style={styles.sipStripLabel}>Preview monthly SIP split</Text>
        <View style={styles.sipStripRow}>
          {SIP_PRESETS.map((amt) => {
            const active = sipPreview === amt;
            return (
              <Pressable
                key={amt}
                onPress={() => {
                  Haptics.selectionAsync().catch(() => {});
                  setSipPreview(amt);
                }}
                style={[styles.sipChip, active && styles.sipChipActive]}
              >
                <Text
                  style={[
                    styles.sipChipText,
                    active && styles.sipChipTextActive,
                  ]}
                >
                  {formatInr(amt, true)}
                </Text>
              </Pressable>
            );
          })}
        </View>
      </View>

      {/* Single unified Basket Blueprint card (every sleeve tappable) */}
      <Card style={styles.blueprintCard}>
        <View style={styles.blueprintHeader}>
          <Text style={styles.blueprintTitle}>Basket Blueprint</Text>
          <Text style={styles.blueprintMeta}>
            {basket.schemes.length} sleeves · 100%
          </Text>
        </View>

        <View style={styles.sleeveList}>
          {basket.schemes.map((scheme, idx) => {
            const rupees = Math.round((sipPreview * scheme.weightPct) / 100);
            return (
              <Pressable
                key={`${basket.id}-${scheme.name}`}
                onPress={() => {
                  Haptics.selectionAsync().catch(() => {});
                  setActiveScheme(scheme);
                }}
                style={({ pressed }) => [
                  styles.sleeveRow,
                  idx > 0 && styles.sleeveDivider,
                  pressed && { backgroundColor: palette.surfaceMuted },
                ]}
              >
                <View style={styles.sleeveLeft}>
                  <Text style={styles.sleeveTitle}>
                    {schemesUnlocked ? scheme.name : scheme.category}
                  </Text>
                  <Text style={styles.sleeveRole}>
                    {schemesUnlocked
                      ? `${scheme.category} · ${scheme.role}`
                      : scheme.role}
                  </Text>
                </View>
                <View style={styles.sleeveRight}>
                  <View style={styles.sleeveNumsRow}>
                    <Text style={styles.weightText}>
                      {scheme.weightPct}% · {formatInr(rupees)}/mo
                    </Text>
                    <ChevronRightIcon size={14} />
                  </View>
                  <AnimatedBar
                    pct={(scheme.weightPct / maxWeight) * 100}
                    color={isAssigned ? palette.ink : palette.bronze}
                    trackColor={palette.surfaceMuted}
                    height={4}
                    delay={idx * 35}
                    style={{ width: 68 }}
                  />
                </View>
              </Pressable>
            );
          })}
        </View>

        {!schemesUnlocked ? (
          <View style={styles.lockFooter}>
            <LockIcon size={13} color={palette.inkMuted} />
            <Text style={styles.lockFooterText}>
              Exact AMC Regular Growth scheme names unlock after KYC verification.
            </Text>
          </View>
        ) : null}
      </Card>

      <Text style={styles.disclaimer}>
        Mutual fund investments are subject to market risks. Read all scheme
        related documents carefully. Past performance is not indicative of
        future returns.
      </Text>

      <SleeveDetailSheet
        visible={Boolean(activeScheme)}
        scheme={activeScheme}
        basketName={basket.name}
        monthlySipInr={sipPreview}
        schemesUnlocked={schemesUnlocked}
        onClose={() => setActiveScheme(null)}
      />

      <BasketCompareSheet
        visible={compareOpen}
        assignedBasketId={assignedBasket.id}
        onClose={() => setCompareOpen(false)}
        onSelectBasket={(b) => {
          setCompareOpen(false);
          setSelectedId(b.id);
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
    paddingBottom: 30,
    gap: 14,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: 10,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 27,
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
  comparePill: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.pill,
    paddingHorizontal: 11,
    paddingVertical: 6,
    marginTop: 4,
  },
  comparePillText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.ink,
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
    justifyContent: 'center',
  },
  selectorChipActive: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
  },
  selectorInner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  matchDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: palette.acidDark,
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
    borderRadius: radius.lg,
    gap: 12,
  },
  basketTitle: {
    fontFamily: fonts.displayBold,
    fontSize: 24,
    letterSpacing: -0.6,
    color: palette.ink,
  },
  basketDesc: {
    fontFamily: fonts.sans,
    fontSize: 13,
    lineHeight: 19,
    color: palette.inkSecondary,
  },
  factStrip: {
    flexDirection: 'row',
    borderTopWidth: 1,
    borderBottomWidth: 1,
    paddingVertical: 11,
    gap: 8,
  },
  factCol: {
    flex: 1,
    gap: 2,
  },
  factLabel: {
    fontFamily: fonts.sans,
    fontSize: 10.5,
    color: palette.inkMuted,
  },
  factValue: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  sipStripWrap: {
    gap: 7,
  },
  sipStripLabel: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11.5,
    color: palette.inkSecondary,
  },
  sipStripRow: {
    flexDirection: 'row',
    gap: 8,
  },
  sipChip: {
    flex: 1,
    paddingVertical: 7,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    backgroundColor: palette.surface,
    alignItems: 'center',
  },
  sipChipActive: {
    backgroundColor: palette.ink,
    borderColor: palette.ink,
  },
  sipChipText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.inkSecondary,
    fontVariant: ['tabular-nums'],
  },
  sipChipTextActive: {
    color: palette.acid,
  },
  blueprintCard: {
    padding: 0,
    overflow: 'hidden',
  },
  blueprintHeader: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingTop: 15,
    paddingBottom: 11,
    borderBottomWidth: 1,
    borderBottomColor: palette.border,
  },
  blueprintTitle: {
    fontFamily: fonts.display,
    fontSize: 17,
    letterSpacing: -0.35,
    color: palette.ink,
  },
  blueprintMeta: {
    fontFamily: fonts.sansMedium,
    fontSize: 11.5,
    color: palette.inkMuted,
    fontVariant: ['tabular-nums'],
  },
  sleeveList: {
    paddingHorizontal: 0,
  },
  sleeveRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    paddingVertical: 12,
    paddingHorizontal: 16,
  },
  sleeveDivider: {
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  sleeveLeft: {
    flex: 1,
    gap: 2,
  },
  sleeveTitle: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
    color: palette.ink,
  },
  sleeveRole: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkSecondary,
  },
  sleeveRight: {
    alignItems: 'flex-end',
    gap: 5,
  },
  sleeveNumsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  weightText: {
    fontFamily: fonts.sansBold,
    fontSize: 12,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  lockFooter: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 16,
    paddingVertical: 11,
    backgroundColor: palette.surfaceMuted,
    borderTopWidth: 1,
    borderTopColor: palette.border,
  },
  lockFooterText: {
    flex: 1,
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16,
    color: palette.inkSecondary,
  },
  disclaimer: {
    fontFamily: fonts.sans,
    fontSize: 11,
    lineHeight: 16,
    color: palette.inkMuted,
    marginTop: 2,
  },
});
