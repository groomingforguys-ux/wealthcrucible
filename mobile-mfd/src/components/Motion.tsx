import React, { useEffect, useRef, useState } from 'react';
import {
  Animated,
  Pressable,
  StyleSheet,
  Text,
  View,
  type LayoutChangeEvent,
  type StyleProp,
  type TextStyle,
  type ViewStyle,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import Svg, { Circle } from 'react-native-svg';
import {
  EASE_OUT,
  MOTION_DURATION,
  SPRING_TACTILE,
  useGsapNumber,
  useGsapProgress,
  useReduceMotion,
} from '../lib/motion';
import { fonts, palette } from '../theme/tokens';

/**
 * Staggered entrance container running strictly on the native UI thread.
 * Starts from subtle scale(0.985) + translateY(10) + opacity(0) — never scale(0).
 */
export const FadeInView: React.FC<{
  children: React.ReactNode;
  delay?: number;
  offsetY?: number;
  duration?: number;
  style?: StyleProp<ViewStyle>;
}> = ({
  children,
  delay = 0,
  offsetY = 10,
  duration = MOTION_DURATION.card,
  style,
}) => {
  const reduceMotion = useReduceMotion();
  const progress = useRef(new Animated.Value(reduceMotion ? 1 : 0)).current;

  useEffect(() => {
    if (reduceMotion) {
      progress.setValue(1);
      return;
    }
    progress.setValue(0);
    const anim = Animated.timing(progress, {
      toValue: 1,
      duration,
      delay,
      easing: EASE_OUT,
      useNativeDriver: true,
    });
    anim.start();
    return () => anim.stop();
  }, [delay, duration, progress, reduceMotion]);

  const translateY = progress.interpolate({
    inputRange: [0, 1],
    outputRange: [reduceMotion ? 0 : offsetY, 0],
  });

  const scale = progress.interpolate({
    inputRange: [0, 1],
    outputRange: [reduceMotion ? 1 : 0.985, 1],
  });

  return (
    <Animated.View
      style={[
        style,
        {
          opacity: progress,
          transform: [{ translateY }, { scale }],
        },
      ]}
    >
      {children}
    </Animated.View>
  );
};

/**
 * GPU-composited progress / allocation bar fill using translateX inside overflow:hidden.
 * Smoothly retargets when `pct` changes (no layout thrash, 60fps native driver).
 */
export const AnimatedBar: React.FC<{
  pct: number;
  color: string;
  trackColor?: string;
  height?: number;
  delay?: number;
  style?: StyleProp<ViewStyle>;
}> = ({
  pct,
  color,
  trackColor = palette.surfaceMuted,
  height = 7,
  delay = 0,
  style,
}) => {
  const reduceMotion = useReduceMotion();
  const [trackWidth, setTrackWidth] = useState(0);
  const clamped = Math.max(0, Math.min(100, pct)) / 100;
  const animVal = useRef(new Animated.Value(reduceMotion ? clamped : 0)).current;

  useEffect(() => {
    if (reduceMotion) {
      animVal.setValue(clamped);
      return;
    }
    const anim = Animated.timing(animVal, {
      toValue: clamped,
      duration: MOTION_DURATION.bar,
      delay,
      easing: EASE_OUT,
      useNativeDriver: true,
    });
    anim.start();
    return () => anim.stop();
  }, [clamped, delay, animVal, reduceMotion]);

  const onLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== trackWidth) {
      setTrackWidth(w);
    }
  };

  const translateX = animVal.interpolate({
    inputRange: [0, 1],
    outputRange: [trackWidth > 0 ? -trackWidth : -240, 0],
  });

  return (
    <View
      onLayout={onLayout}
      style={[
        styles.barTrack,
        { height, backgroundColor: trackColor },
        style,
      ]}
    >
      {trackWidth > 0 ? (
        <Animated.View
          style={{
            width: trackWidth,
            height: '100%',
            borderRadius: 99,
            backgroundColor: color,
            transform: [{ translateX }],
          }}
        />
      ) : null}
    </View>
  );
};

/**
 * GSAP-driven animated financial number with tabular-nums alignment.
 */
export const AnimatedNumber: React.FC<{
  value: number;
  formatter: (val: number) => string;
  duration?: number;
  delay?: number;
  decimals?: number;
  from?: number;
  style?: StyleProp<TextStyle>;
}> = ({
  value,
  formatter,
  duration = MOTION_DURATION.countUp,
  delay = 0,
  decimals = 0,
  from = 0,
  style,
}) => {
  const animatedVal = useGsapNumber(value, { duration, delay, decimals, from });
  return <Text style={[styles.tabular, style]}>{formatter(animatedVal)}</Text>;
};

/**
 * GSAP-animated SVG ring displaying suitability score (0–100).
 */
export const ScoreRing: React.FC<{
  score: number;
  size?: number;
  strokeWidth?: number;
  trackColor?: string;
  progressColor?: string;
  textColor?: string;
  subColor?: string;
}> = ({
  score,
  size = 64,
  strokeWidth = 5,
  trackColor = 'rgba(223, 242, 100, 0.16)',
  progressColor = palette.acid,
  textColor = palette.acid,
  subColor = '#9BA69A',
}) => {
  const clampedScore = Math.max(0, Math.min(100, score));
  const progress = useGsapProgress(clampedScore / 100, {
    duration: 0.78,
    delay: 0.08,
    from: 0,
  });
  const animatedScore = useGsapNumber(clampedScore, {
    duration: 0.78,
    delay: 0.08,
    from: 0,
  });

  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - progress);

  return (
    <View style={{ width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
      <Svg width={size} height={size}>
        <Circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={trackColor}
          strokeWidth={strokeWidth}
          fill="none"
        />
        <Circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={progressColor}
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={`${circumference} ${circumference}`}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </Svg>
      <View style={StyleSheet.absoluteFill} pointerEvents="none">
        <View style={styles.ringLabelWrap}>
          <Text style={[styles.ringScore, { color: textColor }]}>
            {Math.round(animatedScore)}
          </Text>
          <Text style={[styles.ringMax, { color: subColor }]}>/100</Text>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  barTrack: {
    borderRadius: 99,
    overflow: 'hidden',
    width: '100%',
  },
  tabular: {
    fontVariant: ['tabular-nums'],
  },
  ringLabelWrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  ringScore: {
    fontFamily: fonts.sansBold,
    fontSize: 18,
    lineHeight: 20,
    letterSpacing: -0.6,
    fontVariant: ['tabular-nums'],
  },
  ringMax: {
    fontFamily: fonts.sansMedium,
    fontSize: 9,
    lineHeight: 11,
    fontVariant: ['tabular-nums'],
  },
  segTrack: {
    flexDirection: 'row',
    borderRadius: 12,
    padding: 3,
    position: 'relative',
    alignItems: 'center',
  },
  segPill: {
    position: 'absolute',
    top: 3,
    bottom: 3,
    left: 3,
    borderRadius: 9,
  },
  segItem: {
    flex: 1,
    paddingVertical: 8,
    paddingHorizontal: 6,
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 9,
    zIndex: 1,
  },
  segLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    textAlign: 'center',
  },
  segLabelActive: {
    fontFamily: fonts.sansSemiBold,
  },
  shimmerBase: {
    backgroundColor: '#E7F0D8',
    overflow: 'hidden',
    borderRadius: 10,
  },
});

/**
 * Tactile spring-scaled pressable (scale 0.975 on press-in, native driver)
 * with optional expo-haptics selectionAsync feedback.
 */
export const SpringPressable: React.FC<{
  children: React.ReactNode;
  onPress: () => void;
  disabled?: boolean;
  haptic?: boolean;
  scaleTo?: number;
  style?: StyleProp<ViewStyle>;
  contentStyle?: StyleProp<ViewStyle>;
  accessibilityRole?: 'button' | 'tab' | 'checkbox' | 'radio';
  accessibilityState?: { selected?: boolean; checked?: boolean; disabled?: boolean };
  hitSlop?: number;
}> = ({
  children,
  onPress,
  disabled = false,
  haptic = true,
  scaleTo = 0.975,
  style,
  contentStyle,
  accessibilityRole = 'button',
  accessibilityState,
  hitSlop,
}) => {
  const reduceMotion = useReduceMotion();
  const scale = useRef(new Animated.Value(1)).current;

  const springTo = (toValue: number) => {
    if (reduceMotion) return;
    Animated.spring(scale, {
      toValue,
      ...SPRING_TACTILE,
    }).start();
  };

  return (
    <Animated.View style={[{ transform: [{ scale }] }, style]}>
      <Pressable
        disabled={disabled}
        hitSlop={hitSlop}
        accessibilityRole={accessibilityRole}
        accessibilityState={{ disabled, ...accessibilityState }}
        onPressIn={() => {
          if (!disabled) springTo(scaleTo);
        }}
        onPressOut={() => springTo(1)}
        onPress={() => {
          if (disabled) return;
          if (haptic) {
            Haptics.selectionAsync().catch(() => {});
          }
          onPress();
        }}
        style={contentStyle}
      >
        {children}
      </Pressable>
    </Animated.View>
  );
};

export interface SegmentedOption<T extends string> {
  value: T;
  label: string;
}

/**
 * Reusable segmented pill control with a smooth spring-animated sliding pill.
 * Uses only translateX + native driver (100% Expo Go safe, 120fps capable).
 */
export function SlidingSegmentedControl<T extends string>({
  options,
  value,
  onChange,
  variant = 'light',
  style,
}: {
  options: ReadonlyArray<SegmentedOption<T>>;
  value: T;
  onChange: (next: T) => void;
  variant?: 'light' | 'dark';
  style?: StyleProp<ViewStyle>;
}) {
  const reduceMotion = useReduceMotion();
  const [trackWidth, setTrackWidth] = useState(0);
  const innerWidth = Math.max(0, trackWidth - 6);
  const segWidth = options.length > 0 ? innerWidth / options.length : 0;
  const activeIndex = Math.max(
    0,
    options.findIndex((o) => o.value === value)
  );
  const translateX = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (segWidth <= 0) return;
    const targetX = activeIndex * segWidth;
    if (reduceMotion) {
      translateX.setValue(targetX);
      return;
    }
    Animated.spring(translateX, {
      toValue: targetX,
      ...SPRING_TACTILE,
    }).start();
  }, [activeIndex, segWidth, reduceMotion, translateX]);

  const onLayout = (e: LayoutChangeEvent) => {
    const w = e.nativeEvent.layout.width;
    if (w > 0 && w !== trackWidth) {
      setTrackWidth(w);
      if (options.length > 0) {
        const nextSeg = Math.max(0, w - 6) / options.length;
        translateX.setValue(activeIndex * nextSeg);
      }
    }
  };

  const isDark = variant === 'dark';

  return (
    <View
      onLayout={onLayout}
      style={[
        styles.segTrack,
        {
          backgroundColor: isDark
            ? 'rgba(255,255,255,0.08)'
            : palette.surfaceMuted,
        },
        style,
      ]}
    >
      {segWidth > 0 ? (
        <Animated.View
          pointerEvents="none"
          style={[
            styles.segPill,
            {
              width: segWidth,
              backgroundColor: isDark ? palette.acid : palette.surface,
              borderWidth: isDark ? 0 : 1,
              borderColor: palette.border,
              transform: [{ translateX }],
            },
          ]}
        />
      ) : null}
      {options.map((opt) => {
        const active = opt.value === value;
        const textColor = isDark
          ? active
            ? palette.ink
            : '#C7CFC6'
          : active
          ? palette.ink
          : palette.inkSecondary;
        return (
          <Pressable
            key={opt.value}
            accessibilityRole="tab"
            accessibilityState={{ selected: active }}
            onPress={() => {
              if (opt.value === value) return;
              Haptics.selectionAsync().catch(() => {});
              onChange(opt.value);
            }}
            style={styles.segItem}
          >
            <Text
              numberOfLines={1}
              style={[
                styles.segLabel,
                active && styles.segLabelActive,
                { color: textColor },
              ]}
            >
              {opt.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

/**
 * Smooth looping shimmer placeholder (#E7F0D8 / #F5FCEB) respecting reduce-motion.
 */
export const ShimmerBox: React.FC<{
  width?: number | `${number}%`;
  height: number;
  borderRadius?: number;
  style?: StyleProp<ViewStyle>;
}> = ({ width = '100%', height, borderRadius = 10, style }) => {
  const reduceMotion = useReduceMotion();
  const pulse = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (reduceMotion) {
      pulse.setValue(0.35);
      return;
    }
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pulse, {
          toValue: 1,
          duration: 750,
          easing: EASE_OUT,
          useNativeDriver: true,
        }),
        Animated.timing(pulse, {
          toValue: 0,
          duration: 750,
          easing: EASE_OUT,
          useNativeDriver: true,
        }),
      ])
    );
    loop.start();
    return () => loop.stop();
  }, [pulse, reduceMotion]);

  const opacity = pulse.interpolate({
    inputRange: [0, 1],
    outputRange: [0.15, 0.85],
  });

  return (
    <View style={[styles.shimmerBase, { width, height, borderRadius }, style]}>
      <Animated.View
        style={[
          StyleSheet.absoluteFill,
          {
            backgroundColor: palette.bg,
            borderRadius,
            opacity,
          },
        ]}
      />
    </View>
  );
};
