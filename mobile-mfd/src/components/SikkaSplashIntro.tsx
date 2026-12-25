import React, { useEffect, useRef } from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';
import * as Haptics from 'expo-haptics';
import { EASE_OUT, SPRING_SMOOTH, useReduceMotion } from '../lib/motion';
import { fonts, palette } from '../theme/tokens';

interface SikkaSplashIntroProps {
  onFinish: () => void;
}

/**
 * 1.35s Apple WWDC-calibrated launch choreography on Forest Pine (#182418):
 *  0–500ms:    1 → 2 → 3 curved ribbons rise bottom-to-top (stagger 120ms, varied SPRING_SMOOTH)
 *  500–1000ms: Mark glides left as dual-weight "Sikka Wealth" wordmark expands in
 *  1000–1350ms: Cross-fade + subtle scale(1 → 1.02) handoff into underlying screen
 */
export const SikkaSplashIntro: React.FC<SikkaSplashIntroProps> = ({
  onFinish,
}) => {
  const reduceMotion = useReduceMotion();

  const ribbon1 = useRef(new Animated.Value(0)).current; // Bottom foundation
  const ribbon2 = useRef(new Animated.Value(0)).current; // Middle ascending
  const ribbon3 = useRef(new Animated.Value(0)).current; // Top breakout lime
  const markShift = useRef(new Animated.Value(0)).current;
  const wordmarkReveal = useRef(new Animated.Value(0)).current;
  const containerOpacity = useRef(new Animated.Value(1)).current;
  const containerScale = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    const done = { called: false };
    const finish = () => {
      if (done.called) return;
      done.called = true;
      onFinish();
    };

    if (reduceMotion) {
      finish();
      return;
    }

    const timers: ReturnType<typeof setTimeout>[] = [];

    // 0–500ms: Organic staggered bottom → middle → top ribbon rise
    Animated.spring(ribbon1, {
      toValue: 1,
      stiffness: SPRING_SMOOTH.stiffness - 15,
      damping: SPRING_SMOOTH.damping - 1,
      mass: 1,
      useNativeDriver: true,
    }).start();

    timers.push(
      setTimeout(() => {
        Animated.spring(ribbon2, {
          toValue: 1,
          stiffness: SPRING_SMOOTH.stiffness,
          damping: SPRING_SMOOTH.damping,
          mass: 1,
          useNativeDriver: true,
        }).start();
      }, 120)
    );

    timers.push(
      setTimeout(() => {
        Animated.spring(ribbon3, {
          toValue: 1,
          stiffness: SPRING_SMOOTH.stiffness + 25,
          damping: SPRING_SMOOTH.damping + 2,
          mass: 0.96,
          useNativeDriver: true,
        }).start(({ finished }) => {
          if (finished) {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(
              () => {}
            );
          }
        });
      }, 240)
    );

    // 500–1000ms: Mark glides left as dual-weight wordmark expands cleanly
    timers.push(
      setTimeout(() => {
        Animated.parallel([
          Animated.spring(markShift, {
            toValue: 1,
            ...SPRING_SMOOTH,
          }),
          Animated.spring(wordmarkReveal, {
            toValue: 1,
            ...SPRING_SMOOTH,
          }),
        ]).start();
      }, 500)
    );

    // 1000–1350ms: Smooth cross-fade handoff into WelcomeScreen / HomeScreen
    timers.push(
      setTimeout(() => {
        Animated.parallel([
          Animated.timing(containerOpacity, {
            toValue: 0,
            duration: 340,
            easing: EASE_OUT,
            useNativeDriver: true,
          }),
          Animated.timing(containerScale, {
            toValue: 1.02,
            duration: 340,
            easing: EASE_OUT,
            useNativeDriver: true,
          }),
        ]).start(() => finish());
      }, 1000)
    );

    return () => {
      timers.forEach(clearTimeout);
    };
  }, [
    containerOpacity,
    containerScale,
    markShift,
    onFinish,
    reduceMotion,
    ribbon1,
    ribbon2,
    ribbon3,
    wordmarkReveal,
  ]);

  const ribbonAnim = (v: Animated.Value) => ({
    opacity: v,
    transform: [
      {
        translateY: v.interpolate({
          inputRange: [0, 1],
          outputRange: [24, 0],
        }),
      },
    ],
  });

  return (
    <Animated.View
      pointerEvents="auto"
      style={[
        styles.overlay,
        {
          opacity: containerOpacity,
          transform: [{ scale: containerScale }],
        },
      ]}
    >
      <View style={styles.lockup}>
        <Animated.View
          style={[
            styles.markWrap,
            {
              transform: [
                {
                  translateX: markShift.interpolate({
                    inputRange: [0, 1],
                    outputRange: [64, 0],
                  }),
                },
              ],
            },
          ]}
        >
          <Animated.View style={[styles.ribbonLayer, ribbonAnim(ribbon1)]}>
            <Svg width={46} height={46} viewBox="0 0 64 64" fill="none">
              <Path
                d="M 8 48.5 L 16 48.5 C 34 48.5 44.8 43.2 51.2 35.6 L 57.0 40.8 C 49.4 49.8 36.8 56.5 16 56.5 L 8 56.5 Z"
                fill={palette.bg}
              />
            </Svg>
          </Animated.View>
          <Animated.View style={[styles.ribbonLayer, ribbonAnim(ribbon2)]}>
            <Svg width={46} height={46} viewBox="0 0 64 64" fill="none">
              <Path
                d="M 8 36.5 L 15.5 36.5 C 32.5 36.5 43.2 30.8 50.2 21.8 L 56.4 26.6 C 48.2 37.2 35.6 44.5 15.5 44.5 L 8 44.5 Z"
                fill={palette.bg}
              />
            </Svg>
          </Animated.View>
          <Animated.View style={[styles.ribbonLayer, ribbonAnim(ribbon3)]}>
            <Svg width={46} height={46} viewBox="0 0 64 64" fill="none">
              <Path
                d="M 8 24.5 L 15 24.5 C 30 24.5 41 18.5 48.8 7.6 L 55.6 11.4 C 46.6 24.4 33.4 32.5 15 32.5 L 8 32.5 Z"
                fill={palette.acid}
              />
            </Svg>
          </Animated.View>
        </Animated.View>

        <Animated.View
          style={[
            styles.wordmark,
            {
              opacity: wordmarkReveal,
              transform: [
                {
                  translateX: wordmarkReveal.interpolate({
                    inputRange: [0, 1],
                    outputRange: [-14, 0],
                  }),
                },
                {
                  scale: wordmarkReveal.interpolate({
                    inputRange: [0, 1],
                    outputRange: [0.96, 1],
                  }),
                },
              ],
            },
          ]}
        >
          <Text style={styles.sikka}>Sikka</Text>
          <Text style={styles.wealth}>Wealth</Text>
        </Animated.View>
      </View>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  overlay: {
    position: 'absolute',
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
    backgroundColor: palette.ink,
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 999,
  },
  lockup: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  markWrap: {
    width: 46,
    height: 46,
    position: 'relative',
  },
  ribbonLayer: {
    position: 'absolute',
    top: 0,
    left: 0,
  },
  wordmark: {
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 5,
  },
  sikka: {
    fontFamily: fonts.sansBold,
    fontSize: 28,
    letterSpacing: -0.9,
    color: palette.bg,
  },
  wealth: {
    fontFamily: fonts.sans,
    fontSize: 26,
    letterSpacing: -0.35,
    color: '#D4DAD2',
  },
});
