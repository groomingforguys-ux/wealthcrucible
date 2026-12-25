import React from 'react';
import {
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { MFD_BASKETS } from '../lib/mfdConfig';
import { fonts, palette, radius } from '../theme/tokens';
import type { BasketId, MfdBasketSpec } from '../types';
import { CloseIcon } from '../components/Icons';
import { AppButton, Pill } from '../components/Primitives';

interface BasketCompareSheetProps {
  visible: boolean;
  assignedBasketId: BasketId;
  onClose: () => void;
  onSelectBasket: (basket: MfdBasketSpec) => void;
}

const BEST_FOR: Record<BasketId, string> = {
  conservative: 'Near-term goals, stability, and lower drawdown tolerance.',
  moderate: 'Balanced compounding across cycles with a debt/hybrid cushion.',
  aggressive: 'Long horizons (7+ yrs) comfortable riding equity volatility.',
};

function getSplitText(basket: MfdBasketSpec) {
  let eq = 0;
  let debt = 0;
  let hyb = 0;
  for (const a of basket.allocation) {
    if (a.assetClass === 'Equity') eq += a.pct;
    else if (a.assetClass === 'Debt') debt += a.pct;
    else hyb += a.pct;
  }
  return { eq, debt, hyb };
}

export const BasketCompareSheet: React.FC<BasketCompareSheetProps> = ({
  visible,
  assignedBasketId,
  onClose,
  onSelectBasket,
}) => {
  return (
    <Modal
      visible={visible}
      animationType="slide"
      transparent
      onRequestClose={onClose}
    >
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <View style={{ flex: 1 }}>
              <Text style={styles.title}>Compare All 3 Baskets</Text>
              <Text style={styles.sub}>
                Regular Growth plans · ₹0 client fee
              </Text>
            </View>
            <Pressable onPress={onClose} hitSlop={10} style={styles.closeBtn}>
              <CloseIcon />
            </Pressable>
          </View>

          <ScrollView
            showsVerticalScrollIndicator={false}
            contentContainerStyle={styles.content}
          >
            {MFD_BASKETS.map((basket) => {
              const isMatch = basket.id === assignedBasketId;
              const { eq, debt, hyb } = getSplitText(basket);
              return (
                <View
                  key={basket.id}
                  style={[styles.card, isMatch && styles.cardMatch]}
                >
                  <View style={styles.cardTop}>
                    <Text
                      style={[
                        styles.basketName,
                        isMatch && { color: palette.bg },
                      ]}
                    >
                      {basket.name}
                    </Text>
                    {isMatch ? <Pill label="Your match" tone="acid" /> : null}
                  </View>

                  <View style={styles.miniBar}>
                    {eq > 0 ? (
                      <View
                        style={{ flex: eq, backgroundColor: palette.acid }}
                      />
                    ) : null}
                    {debt > 0 ? (
                      <View
                        style={{ flex: debt, backgroundColor: palette.bronze }}
                      />
                    ) : null}
                    {hyb > 0 ? (
                      <View style={{ flex: hyb, backgroundColor: '#647962' }} />
                    ) : null}
                  </View>

                  <Text
                    style={[
                      styles.splitText,
                      isMatch && { color: '#DCE3DC' },
                    ]}
                  >
                    {eq}% Equity · {debt}% Debt
                    {hyb > 0 ? ` · ${hyb}% Hybrid/Arb` : ''}
                  </Text>

                  <View style={styles.factRow}>
                    <Text
                      style={[
                        styles.factText,
                        isMatch && { color: '#B8C4B7' },
                      ]}
                    >
                      Horizon: {basket.horizon} · {basket.riskProfile} ·{' '}
                      {basket.rebalanceCadence.replace(' drift review', '')}
                    </Text>
                  </View>

                  <Text
                    style={[
                      styles.bestFor,
                      isMatch && { color: '#E8EDE7' },
                    ]}
                  >
                    Best for: {BEST_FOR[basket.id]}
                  </Text>

                  <AppButton
                    label={
                      isMatch
                        ? `Start Investing in ${basket.name}`
                        : `View ${basket.name} Sleeves`
                    }
                    variant={isMatch ? 'acid' : 'outline'}
                    onPress={() => onSelectBasket(basket)}
                    style={{ marginTop: 4 }}
                  />
                </View>
              );
            })}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(24, 36, 24, 0.45)',
    justifyContent: 'flex-end',
  },
  sheet: {
    backgroundColor: palette.bg,
    borderTopLeftRadius: radius.lg,
    borderTopRightRadius: radius.lg,
    paddingTop: 10,
    paddingBottom: Platform.OS === 'ios' ? 28 : 18,
    maxHeight: '90%',
  },
  handle: {
    alignSelf: 'center',
    width: 40,
    height: 4,
    borderRadius: 99,
    backgroundColor: palette.borderStrong,
    marginBottom: 12,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingBottom: 12,
    gap: 12,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 22,
    letterSpacing: -0.6,
    color: palette.ink,
  },
  sub: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: palette.inkMuted,
    marginTop: 2,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  content: {
    paddingHorizontal: 20,
    gap: 12,
    paddingBottom: 10,
  },
  card: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: radius.lg,
    padding: 16,
    gap: 8,
  },
  cardMatch: {
    backgroundColor: palette.ink,
    borderColor: '#293829',
  },
  cardTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  basketName: {
    fontFamily: fonts.displayBold,
    fontSize: 20,
    letterSpacing: -0.4,
    color: palette.ink,
  },
  miniBar: {
    flexDirection: 'row',
    height: 7,
    borderRadius: 99,
    overflow: 'hidden',
    gap: 2,
  },
  splitText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12,
    color: palette.ink,
    fontVariant: ['tabular-nums'],
  },
  factRow: {
    flexDirection: 'row',
  },
  factText: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
    fontVariant: ['tabular-nums'],
  },
  bestFor: {
    fontFamily: fonts.sans,
    fontSize: 12,
    lineHeight: 17,
    color: palette.inkSecondary,
  },
});
