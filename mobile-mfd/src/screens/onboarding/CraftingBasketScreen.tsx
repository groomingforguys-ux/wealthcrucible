import React, { useEffect, useRef, useState } from 'react';
import { Animated, StyleSheet, Text, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';
import * as Haptics from 'expo-haptics';
import { EASE_OUT, useReduceMotion } from '../../lib/motion';
import { fonts, palette } from '../../theme/tokens';
import { CheckCircleIcon } from '../../components/Icons';

interface CraftingBasketScreenProps {
  onDone: () => void;
}

const STEPS = [
  'Mapping your horizon & cash flow',
  'Balancing growth & stability',
  'Building your drift-checked basket',
] as const;

export const CraftingBasketScreen: React.FC<CraftingBasketScreenProps> = ({
  onDone,
}) => {
  const reduceMotion = useReduceMotion();
  const [activeCount, setActiveCount] = useState(reduceMotion ? 3 : 0);

  // Staggered spring animations for Sikka's 3-ribbon mark (bottom → middle → top)
  const ribbonBottom = useRef(new Animated.Value(reduceMotion ? 1 : 0)).current;
  const ribbonMid = useRef(new Animated.Value(reduceMotion ? 1 : 0)).current;
  const ribbonTop = useRef(new Animated.Value(reduceMotion ? 1 : 0)).current;
  const lineAnims = useRef(
    STEPS.map(() => new Animated.Value(reduceMotion ? 1 : 0))
  ).current;

  useEffect(() => {
    const doneRef = { called: false };
    const finish = () => {
      if (doneRef.called) return;
      doneRef.called = true;
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(
        () => {}
      );
      onDone();
    };

    if (reduceMotion) {
      const quick = setTimeout(finish, 350);
      return () => clearTimeout(quick);
    }

    // Spring-draw the 3 ribbons from bottom foundation up to the breakout lime curve
    Animated.stagger(130, [
      Animated.spring(ribbonBottom, {
        toValue: 1,
        stiffness: 240,
        damping: 20,
        mass: 0.9,
        useNativeDriver: true,
      }),
      Animated.spring(ribbonMid, {
        toValue: 1,
        stiffness: 240,
        damping: 20,
        mass: 0.9,
        useNativeDriver: true,
      }),
      Animated.spring(ribbonTop, {
        toValue: 1,
        stiffness: 260,
        damping: 18,
        mass: 0.85,
        useNativeDriver: true,
      }),
    ]).start();

    const timers: ReturnType<typeof setTimeout>[] = [];
    STEPS.forEach((_, idx) => {
      timers.push(
        setTimeout(() => {
          setActiveCount(idx + 1);
          Animated.timing(lineAnims[idx], {
            toValue: 1,
            duration: 280,
            easing: EASE_OUT,
            useNativeDriver: true,
          }).start();
        }, 180 + idx * 420)
      );
    });

    timers.push(setTimeout(finish, 1520));
    return () => {
      timers.forEach(clearTimeout);
    };
  }, [lineAnims, onDone, reduceMotion, ribbonBottom, ribbonMid, ribbonTop]);

  const ribbonStyle = (val: Animated.Value, dx: number) => ({
    opacity: val,
    transform: [
      {
        translateX: val.interpolate({
          inputRange: [0, 1],
          outputRange: [dx, 0],
        }),
      },
      {
        scale: val.interpolate({
          inputRange: [0, 1],
          outputRange: [0.92, 1],
        }),
      },
    ],
  });

  return (
    <View style={styles.screen}>
      <View style={styles.markWrap}>
        {/* Layered SVG ribbons so each animates independently on the native UI thread */}
        <Animated.View style={[styles.ribbonLayer, ribbonStyle(ribbonBottom, -14)]}>
          <Svg width={92} height={92} viewBox="0 0 64 64" fill="none">
            <Path
              d="M 8 48.5 L 16 48.5 C 34 48.5 44.8 43.2 51.2 35.6 L 57.0 40.8 C 49.4 49.8 36.8 56.5 16 56.5 L 8 56.5 Z"
              fill={palette.ink}
            />
          </Svg>
        </Animated.View>
        <Animated.View style={[styles.ribbonLayer, ribbonStyle(ribbonMid, -18)]}>
          <Svg width={92} height={92} viewBox="0 0 64 64" fill="none">
            <Path
              d="M 8 36.5 L 15.5 36.5 C 32.5 36.5 43.2 30.8 50.2 21.8 L 56.4 26.6 C 48.2 37.2 35.6 44.5 15.5 44.5 L 8 44.5 Z"
              fill={palette.ink}
            />
          </Svg>
        </Animated.View>
        <Animated.View style={[styles.ribbonLayer, ribbonStyle(ribbonTop, -22)]}>
          <Svg width={92} height={92} viewBox="0 0 64 64" fill="none">
            <Path
              d="M 8 24.5 L 15 24.5 C 30 24.5 41 18.5 48.8 7.6 L 55.6 11.4 C 46.6 24.4 33.4 32.5 15 32.5 L 8 32.5 Z"
              fill={palette.bronze}
            />
          </Svg>
        </Animated.View>
      </View>

      <Text style={styles.title}>Crafting your basket</Text>

      <View style={styles.list}>
        {STEPS.map((label, idx) => {
          const shown = idx < activeCount;
          return (
            <Animated.View
              key={label}
              style={[
                styles.row,
                {
                  opacity: lineAnims[idx],
                  transform: [
                    {
                      translateY: lineAnims[idx].interpolate({
                        inputRange: [0, 1],
                        outputRange: [8, 0],
                      }),
                    },
                  ],
                },
              ]}
            >
              <CheckCircleIcon
                size={17}
                color={shown ? palette.success : palette.inkMuted}
              />
              <Text style={styles.rowText}>{label}</Text>
            </Animated.View>
          );
        })}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: palette.bg,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 28,
    gap: 18,
  },
  markWrap: {
    width: 92,
    height: 92,
    position: 'relative',
  },
  ribbonLayer: {
    position: 'absolute',
    top: 0,
    left: 0,
  },
  title: {
    fontFamily: fonts.displayBold,
    fontSize: 25,
    letterSpacing: -0.7,
    color: palette.ink,
    marginTop: 4,
  },
  list: {
    width: '100%',
    maxWidth: 310,
    gap: 12,
    marginTop: 6,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.border,
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  rowText: {
    flex: 1,
    fontFamily: fonts.sansMedium,
    fontSize: 13.5,
    color: palette.ink,
  },
});
