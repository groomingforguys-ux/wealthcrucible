import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Animated,
  Pressable,
  StyleSheet,
  Text,
  View,
  type LayoutChangeEvent,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { MFD_ARN, MFD_ROLE_LABEL } from '../../lib/mfdConfig';
import {
  EASE_OUT,
  SPRING_SMOOTH,
  STAGGER_MS,
  useReduceMotion,
} from '../../lib/motion';
import { fonts, palette, radius } from '../../theme/tokens';
import { UploadIcon } from '../../components/Icons';
import { AppButton } from '../../components/Primitives';
import { FadeInView, SlidingSegmentedControl } from '../../components/Motion';
import { SikkaLogo } from '../../components/SikkaLogo';

interface WelcomeScreenProps {
  onStartQuiz: () => void;
  onOpenCas: () => void;
  onSignIn: () => void;
}

type SimTab = 'drift' | 'routed';

const COPPER = palette.bronze; // #C68B4B
const MUTED_DEBT_FILL = 'rgba(245, 252, 235, 0.35)';
const TARGET_EQUITY_PCT = 60;
const TARGET_DEBT_PCT = 40;

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({
  onStartQuiz,
  onOpenCas,
  onSignIn,
}) => {
  const reduceMotion = useReduceMotion();
  const [activeTab, setActiveTab] = useState<SimTab>('drift');
  const [trackW, setTrackW] = useState(0);

  const pauseUntilRef = useRef(0);
  const equityAnim = useRef(new Animated.Value(0.74)).current;
  const debtAnim = useRef(new Animated.Value(0.26)).current;
  const contentFade = useRef(new Animated.Value(1)).current;

  const isRouted = activeTab === 'routed';

  // Animate bar widths with critically damped SPRING_SMOOTH (zero overshoot)
  useEffect(() => {
    const targetEq = isRouted ? 0.62 : 0.74;
    const targetDebt = isRouted ? 0.38 : 0.26;

    if (reduceMotion) {
      equityAnim.setValue(targetEq);
      debtAnim.setValue(targetDebt);
      contentFade.setValue(1);
      return;
    }

    contentFade.setValue(0.35);
    Animated.parallel([
      Animated.spring(equityAnim, {
        toValue: targetEq,
        ...SPRING_SMOOTH,
      }),
      Animated.spring(debtAnim, {
        toValue: targetDebt,
        ...SPRING_SMOOTH,
      }),
      Animated.timing(contentFade, {
        toValue: 1,
        duration: 240,
        easing: EASE_OUT,
        useNativeDriver: true,
      }),
    ]).start();
  }, [contentFade, debtAnim, equityAnim, isRouted, reduceMotion]);

  // Smooth auto-cycle: Tab 0 (3.0s) → Tab 1 (3.6s), pausing 8s on user tap
  useEffect(() => {
    if (reduceMotion) return;
    const delayMs = activeTab === 'drift' ? 3000 : 3600;
    const timer = setTimeout(() => {
      if (Date.now() < pauseUntilRef.current) {
        // Re-check once pause window expires
        return;
      }
      setActiveTab((prev) => (prev === 'drift' ? 'routed' : 'drift'));
    }, delayMs);
    return () => clearTimeout(timer);
  }, [activeTab, reduceMotion]);

  // Resume auto-cycle after the 8s user inspection pause
  useEffect(() => {
    if (reduceMotion) return;
    const checker = setInterval(() => {
      if (pauseUntilRef.current > 0 && Date.now() >= pauseUntilRef.current) {
        pauseUntilRef.current = 0;
        setActiveTab((prev) => (prev === 'drift' ? 'routed' : 'drift'));
      }
    }, 1000);
    return () => clearInterval(checker);
  }, [reduceMotion]);

  const handleSelectTab = useCallback((next: SimTab) => {
    Haptics.selectionAsync().catch(() => {});
    pauseUntilRef.current = Date.now() + 8000;
    setActiveTab(next);
  }, []);

  const onTrackLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== trackW) setTrackW(w);
  };

  return (
    <View style={styles.screen}>
      {/* Top: Brand + quiet regulatory line */}
      <FadeInView delay={0} offsetY={6}>
        <View style={styles.brandBlock}>
          <SikkaLogo />
          <Text selectable style={styles.complianceSub}>
            {MFD_ROLE_LABEL}
            {MFD_ARN ? ` · ${MFD_ARN}` : ''}
          </Text>
        </View>
      </FadeInView>

      {/* Center: Interactive 2-State Live Drift-Aware SIP Simulation Card */}
      <FadeInView delay={STAGGER_MS} offsetY={10}>
        <View style={styles.stageCard}>
          {/* Compact 2-tab pill toggle */}
          <SlidingSegmentedControl<SimTab>
            variant="dark"
            options={[
              { value: 'drift', label: 'Market drifts' },
              { value: 'routed', label: 'Sikka SIP routes' },
            ]}
            value={activeTab}
            onChange={handleSelectTab}
          />

          {/* Status pill row (compact, zero layout jump) */}
          <Animated.View style={[styles.badgeRow, { opacity: contentFade }]}>
            {isRouted ? (
              <>
                <View style={styles.sipRoutePill}>
                  <Text style={styles.sipRoutePillText}>
                    Next ₹25,000 SIP → Debt &amp; Gold
                  </Text>
                </View>
                <View style={styles.onTargetPill}>
                  <Text style={styles.onTargetPillText}>On target ✓</Text>
                </View>
              </>
            ) : (
              <View style={styles.driftPill}>
                <Text style={styles.driftPillText}>+14% off target</Text>
              </View>
            )}
          </Animated.View>

          {/* Animated horizontal allocation rows with dashed target markers */}
          <View style={styles.barsBlock}>
            {/* Equity row (Target 60%) */}
            <View style={styles.barRowGroup}>
              <View style={styles.barHeader}>
                <Text style={styles.barLabel}>
                  Equity <Text style={styles.barTargetText}>(target 60%)</Text>
                </Text>
                <Text
                  style={[
                    styles.barPct,
                    { color: isRouted ? palette.bg : COPPER },
                  ]}
                >
                  {isRouted ? '62%' : '74%'}
                </Text>
              </View>
              <View style={styles.barTrack} onLayout={onTrackLayout}>
                {trackW > 0 ? (
                  <Animated.View
                    style={[
                      styles.barFill,
                      {
                        width: trackW,
                        backgroundColor: isRouted
                          ? 'rgba(245, 252, 235, 0.78)'
                          : COPPER,
                        transform: [
                          {
                            translateX: equityAnim.interpolate({
                              inputRange: [0, 1],
                              outputRange: [-trackW, 0],
                            }),
                          },
                        ],
                      },
                    ]}
                  />
                ) : null}
                <View
                  pointerEvents="none"
                  style={[
                    styles.targetMarker,
                    { left: `${TARGET_EQUITY_PCT}%` },
                  ]}
                />
              </View>
            </View>

            {/* Debt & Gold row (Target 40%) */}
            <View style={styles.barRowGroup}>
              <View style={styles.barHeader}>
                <Text style={styles.barLabel}>
                  Debt &amp; Gold{' '}
                  <Text style={styles.barTargetText}>(target 40%)</Text>
                </Text>
                <Text
                  style={[
                    styles.barPct,
                    { color: isRouted ? palette.acid : '#C7CFC6' },
                  ]}
                >
                  {isRouted ? '38%' : '26%'}
                </Text>
              </View>
              <View style={styles.barTrack}>
                {trackW > 0 ? (
                  <Animated.View
                    style={[
                      styles.barFill,
                      {
                        width: trackW,
                        backgroundColor: isRouted
                          ? palette.acid
                          : MUTED_DEBT_FILL,
                        transform: [
                          {
                            translateX: debtAnim.interpolate({
                              inputRange: [0, 1],
                              outputRange: [-trackW, 0],
                            }),
                          },
                        ],
                      },
                    ]}
                  />
                ) : null}
                <View
                  pointerEvents="none"
                  style={[
                    styles.targetMarker,
                    { left: `${TARGET_DEBT_PCT}%` },
                  ]}
                />
              </View>
            </View>
          </View>

          {/* Bottom divider + 1-line outcome strip */}
          <Animated.View style={[styles.outcomeRow, { opacity: contentFade }]}>
            <Text numberOfLines={1} style={styles.outcomeText}>
              {isRouted
                ? '₹0 sold · ₹0 tax triggered · ₹0 Sikka fee'
                : 'Typical rebalance: sell equity · triggers tax & exit load'}
            </Text>
            <Text style={styles.microCaption}>Illustrative allocation</Text>
          </Animated.View>
        </View>
      </FadeInView>

      {/* Hero Copy: Crisp & minimal */}
      <FadeInView delay={STAGGER_MS * 2} offsetY={10}>
        <View style={styles.heroText}>
          <Text style={styles.headline}>
            Mutual fund baskets built for you.
          </Text>
          <Text style={styles.subline}>
            2-minute check-in. Tailored to your goals and kept on track.
          </Text>
        </View>
      </FadeInView>

      {/* Bottom Thumb Zone */}
      <FadeInView delay={STAGGER_MS * 3} offsetY={8}>
        <View style={styles.ctaBlock}>
          <AppButton
            label="Build My Basket"
            variant="acid"
            onPress={onStartQuiz}
          />
          <AppButton
            label="Upload Existing Funds (CAS PDF)"
            variant="outline"
            icon={<UploadIcon size={16} color={palette.ink} />}
            onPress={onOpenCas}
          />
          <Pressable onPress={onSignIn} style={styles.signInLink}>
            <Text style={styles.signInText}>
              Have an account?{' '}
              <Text style={styles.signInAccent}>Sign in</Text>
            </Text>
          </Pressable>
        </View>
      </FadeInView>
    </View>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: palette.bg,
    paddingHorizontal: 22,
    paddingTop: 18,
    paddingBottom: 18,
    justifyContent: 'space-between',
  },
  brandBlock: {
    gap: 5,
  },
  complianceSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  stageCard: {
    minHeight: 228,
    backgroundColor: palette.ink,
    borderRadius: radius.lg,
    padding: 16,
    justifyContent: 'space-between',
    gap: 12,
  },
  badgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 6,
    minHeight: 24,
  },
  driftPill: {
    backgroundColor: 'rgba(198, 139, 75, 0.18)',
    borderWidth: 1,
    borderColor: 'rgba(198, 139, 75, 0.45)',
    borderRadius: radius.pill,
    paddingHorizontal: 10,
    paddingVertical: 3.5,
  },
  driftPillText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 10.5,
    color: COPPER,
    fontVariant: ['tabular-nums'],
  },
  sipRoutePill: {
    backgroundColor: 'rgba(223, 242, 100, 0.16)',
    borderWidth: 1,
    borderColor: 'rgba(223, 242, 100, 0.42)',
    borderRadius: radius.pill,
    paddingHorizontal: 9,
    paddingVertical: 3.5,
  },
  sipRoutePillText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 10.5,
    color: palette.acid,
    fontVariant: ['tabular-nums'],
  },
  onTargetPill: {
    backgroundColor: palette.acid,
    borderRadius: radius.pill,
    paddingHorizontal: 9,
    paddingVertical: 3.5,
  },
  onTargetPillText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 10.5,
    color: palette.ink,
  },
  barsBlock: {
    gap: 12,
  },
  barRowGroup: {
    gap: 5,
  },
  barHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  barLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: palette.bg,
  },
  barTargetText: {
    fontFamily: fonts.sans,
    fontSize: 11,
    color: '#9BA69A',
    fontVariant: ['tabular-nums'],
  },
  barPct: {
    fontFamily: fonts.sansBold,
    fontSize: 13,
    fontVariant: ['tabular-nums'],
  },
  barTrack: {
    height: 11,
    borderRadius: 99,
    backgroundColor: 'rgba(255, 255, 255, 0.09)',
    overflow: 'hidden',
    position: 'relative',
  },
  barFill: {
    height: '100%',
    borderRadius: 99,
  },
  targetMarker: {
    position: 'absolute',
    top: -1,
    bottom: -1,
    width: 0,
    borderLeftWidth: 1.5,
    borderStyle: 'dashed',
    borderColor: 'rgba(245, 252, 235, 0.72)',
  },
  outcomeRow: {
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.1)',
    paddingTop: 10,
    gap: 3,
  },
  outcomeText: {
    fontFamily: fonts.sansMedium,
    fontSize: 11,
    color: '#DCE2DA',
    fontVariant: ['tabular-nums'],
  },
  microCaption: {
    fontFamily: fonts.sans,
    fontSize: 9.5,
    color: '#889487',
    textAlign: 'right',
  },
  heroText: {
    gap: 8,
  },
  headline: {
    fontFamily: fonts.displayBold,
    fontSize: 33,
    lineHeight: 37,
    letterSpacing: -1.0,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sans,
    fontSize: 14.5,
    lineHeight: 21,
    color: palette.inkSecondary,
  },
  ctaBlock: {
    gap: 10,
  },
  signInLink: {
    alignItems: 'center',
    paddingVertical: 6,
  },
  signInText: {
    fontFamily: fonts.sans,
    fontSize: 13.5,
    color: palette.inkSecondary,
  },
  signInAccent: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
    textDecorationLine: 'underline',
  },
});
