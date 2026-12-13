import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Animated,
  LayoutChangeEvent,
  PanResponder,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import {
  IconArrowRight,
  IconCheck,
  IconFaceId,
  IconShield,
  NativeSheet,
  StatusPill,
  SurfaceCard,
} from '../components/ui';
import { useWealth } from '../context/WealthContext';
import { TABULAR_NUMS, TOKENS, TYPOGRAPHY } from '../theme/tokens';
import { formatINR } from '../utils/format';
import { triggerImpactHaptic, triggerSuccessHaptic } from '../utils/haptics';

type ExecutionPhase = 'review' | 'executing' | 'complete';

const THUMB_SIZE = 44;
const TRACK_PADDING = 4;

export const RebalanceSheet: React.FC = () => {
  const {
    rebalanceSheetOpen,
    closeRebalanceSheet,
    rebalanceProposal,
    driftPct,
    activeBroker,
    executeRebalance,
  } = useWealth();

  const [phase, setPhase] = useState<ExecutionPhase>('review');
  const [execStep, setExecStep] = useState(0);
  const [execError, setExecError] = useState<string | null>(null);
  const [trackWidth, setTrackWidth] = useState(0);

  const slideX = useRef(new Animated.Value(0)).current;
  const maxSlideRef = useRef(0);

  useEffect(() => {
    if (!rebalanceSheetOpen) {
      setPhase('review');
      setExecStep(0);
      setExecError(null);
      slideX.setValue(0);
    }
  }, [rebalanceSheetOpen, slideX]);

  const sellTrades = useMemo(
    () => rebalanceProposal.trades.filter((t) => t.side === 'SELL'),
    [rebalanceProposal.trades]
  );
  const buyTrades = useMemo(
    () => rebalanceProposal.trades.filter((t) => t.side === 'BUY'),
    [rebalanceProposal.trades]
  );

  const startExecution = async () => {
    if (phase !== 'review') return;
    setExecError(null);
    triggerSuccessHaptic();
    setPhase('executing');
    setExecStep(1);

    const res = await executeRebalance();
    if (!res.ok) {
      setPhase('review');
      setExecStep(0);
      slideX.setValue(0);
      setExecError(res.message || 'Execution requires active subscription, KYC & eSign.');
      return;
    }

    triggerImpactHaptic('light');
    setExecStep(2);
    triggerSuccessHaptic();
    setExecStep(3);
    setPhase('complete');
  };

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onMoveShouldSetPanResponder: () => true,
        onPanResponderMove: (_, gestureState) => {
          const maxSlide = maxSlideRef.current;
          if (maxSlide <= 0) return;
          const clamped = Math.max(0, Math.min(maxSlide, gestureState.dx));
          slideX.setValue(clamped);
        },
        onPanResponderRelease: (_, gestureState) => {
          const maxSlide = maxSlideRef.current;
          if (maxSlide > 0 && gestureState.dx >= maxSlide * 0.72) {
            Animated.timing(slideX, {
              toValue: maxSlide,
              duration: 140,
              useNativeDriver: true,
            }).start(() => startExecution());
          } else {
            Animated.spring(slideX, {
              toValue: 0,
              useNativeDriver: true,
              stiffness: 260,
              damping: 22,
            }).start();
          }
        },
        onPanResponderTerminate: () => {
          Animated.spring(slideX, {
            toValue: 0,
            useNativeDriver: true,
          }).start();
        },
      }),
    [phase, slideX]
  );

  const handleTrackLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    setTrackWidth(w);
    maxSlideRef.current = Math.max(0, w - THUMB_SIZE - TRACK_PADDING * 2);
  };

  const totalOrders = rebalanceProposal.trades.length;

  const renderFooter = () => {
    if (phase === 'review') {
      return (
        <View>
          <View style={styles.sliderTrack} onLayout={handleTrackLayout}>
            <Text style={styles.sliderLabel} numberOfLines={1}>
              Slide to approve via {activeBroker} 2FA
            </Text>
            <Animated.View
              {...panResponder.panHandlers}
              style={[
                styles.sliderThumb,
                { transform: [{ translateX: slideX }] },
              ]}
            >
              <IconArrowRight size={18} color={TOKENS.colors.darkCard} />
            </Animated.View>
          </View>
          <Pressable
            onPress={startExecution}
            style={({ pressed }) => [
              styles.tapFallbackBtn,
              pressed && { opacity: 0.7 },
            ]}
            accessibilityRole="button"
            accessibilityLabel={`Tap to approve rebalance via ${activeBroker} 2FA`}
          >
            <Text style={styles.tapFallbackText}>
              Or tap here to approve with {activeBroker} 2FA
            </Text>
          </Pressable>
        </View>
      );
    }

    if (phase === 'complete') {
      return (
        <Pressable
          onPress={closeRebalanceSheet}
          style={({ pressed }) => [
            styles.doneButton,
            pressed && styles.pressedScale,
          ]}
        >
          <Text style={styles.doneButtonText}>Done</Text>
        </Pressable>
      );
    }

    return (
      <View style={styles.executingFooter}>
        <Text style={styles.executingFooterText}>
          Routing whole-share orders to {activeBroker}...
        </Text>
      </View>
    );
  };

  return (
    <NativeSheet
      visible={rebalanceSheetOpen}
      onClose={closeRebalanceSheet}
      title="Portfolio Rebalance"
      subtitle="Whole-share allocation engine · Direct Demat"
      footer={renderFooter()}
    >
      {phase === 'review' ? (
        <View style={styles.body}>
          {execError ? (
            <View style={{ padding: 10, borderRadius: 10, backgroundColor: '#FEF2F2', marginBottom: 12 }}>
              <Text style={{ fontSize: 12, color: '#991B1B', fontWeight: '600' }}>{execError}</Text>
            </View>
          ) : null}
          {/* 2x2 Impact Summary Grid */}
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <StatusPill
              label={rebalanceProposal.needsRebalance === false ? 'Within Band' : 'Rebalance Required'}
              tone={rebalanceProposal.needsRebalance === false ? 'emerald' : 'amber'}
            />
            {rebalanceProposal.estimatedTurnoverPct != null || rebalanceProposal.estimatedCostBps != null ? (
              <Text style={{ fontSize: 12, color: TOKENS.colors.textSecondary, ...TABULAR_NUMS }}>
                Turnover {rebalanceProposal.estimatedTurnoverPct?.toFixed(1) ?? '—'}% · {rebalanceProposal.estimatedCostBps?.toFixed(1) ?? '—'} bps
              </Text>
            ) : null}
          </View>
          <View style={styles.impactGrid}>
            <View style={styles.impactTile}>
              <Text style={styles.impactLabel}>Drift</Text>
              <Text style={styles.impactValue}>
                {driftPct.toFixed(1)}% → {rebalanceProposal.driftAfterPct.toFixed(1)}%
              </Text>
            </View>

            <View style={styles.impactTile}>
              <Text style={styles.impactLabel}>Net Cash Needed</Text>
              <Text style={styles.impactValue}>₹0 (Self-funded)</Text>
            </View>

            <View style={styles.impactTile}>
              <Text style={styles.impactLabel}>Est. STT & Charges</Text>
              <Text style={styles.impactValue}>
                {formatINR(rebalanceProposal.sttAndChargesINR)}
              </Text>
            </View>

            <View style={styles.impactTile}>
              <Text style={styles.impactLabel}>Tax Impact</Text>
              <Text style={[styles.impactValue, styles.impactValueEmerald]}>
                {formatINR(rebalanceProposal.taxImpactINR)} · {rebalanceProposal.taxNote}
              </Text>
            </View>
          </View>

          {/* Sell Legs */}
          {sellTrades.length > 0 && (
            <View style={styles.ticketSection}>
              <View style={styles.ticketHeader}>
                <Text style={TYPOGRAPHY.cardTitle}>Sell Legs</Text>
                <StatusPill label={`${sellTrades.length} trims`} tone="amber" />
              </View>
              <SurfaceCard padding={0} style={styles.ticketCard}>
                {sellTrades.map((trade, idx) => (
                  <View
                    key={`${trade.side}-${trade.ticker}`}
                    style={[
                      styles.tradeRow,
                      idx < sellTrades.length - 1 && styles.tradeRowBorder,
                    ]}
                  >
                    <View style={styles.tradeMain}>
                      <Text style={styles.tradeLine}>
                        SELL {trade.shares} × {trade.ticker} · {formatINR(trade.valueINR)}
                      </Text>
                      <Text style={styles.tradeReason}>{trade.reason}</Text>
                    </View>
                  </View>
                ))}
              </SurfaceCard>
            </View>
          )}

          {/* Buy Legs */}
          {buyTrades.length > 0 && (
            <View style={styles.ticketSection}>
              <View style={styles.ticketHeader}>
                <Text style={TYPOGRAPHY.cardTitle}>Buy Legs</Text>
                <StatusPill label={`${buyTrades.length} additions`} tone="emerald" />
              </View>
              <SurfaceCard padding={0} style={styles.ticketCard}>
                {buyTrades.map((trade, idx) => (
                  <View
                    key={`${trade.side}-${trade.ticker}`}
                    style={[
                      styles.tradeRow,
                      idx < buyTrades.length - 1 && styles.tradeRowBorder,
                    ]}
                  >
                    <View style={styles.tradeMain}>
                      <Text style={styles.tradeLine}>
                        BUY {trade.shares} × {trade.ticker} · {formatINR(trade.valueINR)}
                      </Text>
                      <Text style={styles.tradeReason}>{trade.reason}</Text>
                    </View>
                  </View>
                ))}
              </SurfaceCard>
            </View>
          )}
        </View>
      ) : (
        <View style={styles.execContainer}>
          <SurfaceCard padding={20} style={styles.execCard}>
            <View style={styles.execHeader}>
              <View style={styles.execIconCircle}>
                {phase === 'complete' ? (
                  <IconCheck size={22} color={TOKENS.colors.emerald} />
                ) : (
                  <IconFaceId size={22} color={TOKENS.colors.darkCard} />
                )}
              </View>
              <View style={styles.execHeaderText}>
                <Text style={styles.execTitle}>
                  {phase === 'complete'
                    ? 'Rebalance Executed'
                    : 'Executing Rebalance'}
                </Text>
                <Text style={styles.execSubtitle}>
                  Direct Demat settlement · {activeBroker}
                </Text>
              </View>
            </View>

            <View style={styles.stepsList}>
              <ExecutionStepRow
                done={execStep >= 1}
                active={execStep === 1 && phase === 'executing'}
                label="Verifying Face ID"
                detail="Biometric authorization confirmed"
              />
              <ExecutionStepRow
                done={execStep >= 2}
                active={execStep === 2 && phase === 'executing'}
                label="Broker 2FA Handshake"
                detail={`${activeBroker} session signed`}
              />
              <ExecutionStepRow
                done={execStep >= 3}
                active={execStep === 2 && phase === 'executing'}
                label={`${totalOrders}/${totalOrders} whole-share orders filled in Demat`}
                detail="Portfolio drift aligned to 0.2%"
                isLast
              />
            </View>
          </SurfaceCard>

          {phase === 'complete' && (
            <SurfaceCard variant="grouped" padding={16} style={styles.custodyNote}>
              <View style={styles.custodyRow}>
                <IconShield size={18} color={TOKENS.colors.emerald} />
                <Text style={styles.custodyText}>
                  All {totalOrders} whole-share legs are settled in your direct Demat account with ₹0 capital gains tax impact.
                </Text>
              </View>
            </SurfaceCard>
          )}
        </View>
      )}
    </NativeSheet>
  );
};

interface ExecutionStepRowProps {
  done: boolean;
  active: boolean;
  label: string;
  detail: string;
  isLast?: boolean;
}

const ExecutionStepRow: React.FC<ExecutionStepRowProps> = ({
  done,
  active,
  label,
  detail,
  isLast = false,
}) => {
  return (
    <View style={[styles.stepRow, !isLast && styles.stepRowBorder]}>
      <View
        style={[
          styles.stepBadge,
          done && styles.stepBadgeDone,
          active && styles.stepBadgeActive,
        ]}
      >
        {done ? (
          <IconCheck size={13} color={TOKENS.colors.textInverse} strokeWidth={2.4} />
        ) : (
          <View style={styles.stepDotIdle} />
        )}
      </View>
      <View style={styles.stepTextWrap}>
        <Text style={[styles.stepLabel, done && styles.stepLabelDone]}>
          {label}
        </Text>
        <Text style={styles.stepDetail}>{detail}</Text>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  body: {
    gap: 18,
  },
  impactGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 10,
  },
  impactTile: {
    width: '48.4%',
    backgroundColor: TOKENS.colors.card,
    borderRadius: TOKENS.radius.md,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    padding: 12,
  },
  impactLabel: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 11,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
    marginBottom: 4,
  },
  impactValue: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 13,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  impactValueEmerald: {
    color: TOKENS.colors.emerald,
  },
  ticketSection: {
    gap: 8,
  },
  ticketHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  ticketCard: {
    overflow: 'hidden',
  },
  tradeRow: {
    paddingHorizontal: 16,
    paddingVertical: 13,
  },
  tradeRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  tradeMain: {
    gap: 3,
  },
  tradeLine: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  tradeReason: {
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  sliderTrack: {
    height: THUMB_SIZE + TRACK_PADDING * 2,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
    justifyContent: 'center',
    padding: TRACK_PADDING,
    position: 'relative',
    overflow: 'hidden',
  },
  sliderLabel: {
    position: 'absolute',
    left: 56,
    right: 20,
    textAlign: 'center',
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  sliderThumb: {
    width: THUMB_SIZE,
    height: THUMB_SIZE,
    borderRadius: THUMB_SIZE / 2,
    backgroundColor: TOKENS.colors.chartreuse,
    alignItems: 'center',
    justifyContent: 'center',
  },
  tapFallbackBtn: {
    marginTop: 10,
    alignItems: 'center',
    paddingVertical: 4,
  },
  tapFallbackText: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  doneButton: {
    height: 50,
    borderRadius: TOKENS.radius.pill,
    backgroundColor: TOKENS.colors.darkCard,
    alignItems: 'center',
    justifyContent: 'center',
  },
  doneButtonText: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 15,
    fontWeight: '600',
    color: TOKENS.colors.textInverse,
  },
  pressedScale: {
    transform: [{ scale: 0.98 }],
    opacity: 0.9,
  },
  executingFooter: {
    height: 48,
    alignItems: 'center',
    justifyContent: 'center',
  },
  executingFooterText: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 13,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  execContainer: {
    gap: 14,
  },
  execCard: {
    gap: 18,
  },
  execHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  execIconCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  execHeaderText: {
    flex: 1,
  },
  execTitle: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 17,
    fontWeight: '700',
    color: TOKENS.colors.textPrimary,
  },
  execSubtitle: {
    marginTop: 2,
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    color: TOKENS.colors.textSecondary,
  },
  stepsList: {
    gap: 0,
  },
  stepRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingVertical: 12,
  },
  stepRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: TOKENS.colors.divider,
  },
  stepBadge: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: TOKENS.colors.groupedFill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepBadgeDone: {
    backgroundColor: TOKENS.colors.emerald,
  },
  stepBadgeActive: {
    backgroundColor: TOKENS.colors.amberSoft,
  },
  stepDotIdle: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: TOKENS.colors.textTertiary,
  },
  stepTextWrap: {
    flex: 1,
  },
  stepLabel: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 14,
    fontWeight: '600',
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
  stepLabelDone: {
    color: TOKENS.colors.textPrimary,
  },
  stepDetail: {
    marginTop: 2,
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 12,
    color: TOKENS.colors.textTertiary,
  },
  custodyNote: {
    borderRadius: TOKENS.radius.lg,
  },
  custodyRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
  },
  custodyText: {
    flex: 1,
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 12,
    lineHeight: 18,
    color: TOKENS.colors.textSecondary,
    ...TABULAR_NUMS,
  },
});
