import React, { useRef } from 'react';
import {
  ActivityIndicator,
  Animated,
  Pressable,
  StyleSheet,
  Text,
  View,
  type ViewStyle,
} from 'react-native';
import * as Haptics from 'expo-haptics';
import { useReduceMotion } from '../lib/motion';
import { fonts, palette, radius } from '../theme/tokens';

export const Card: React.FC<{
  children: React.ReactNode;
  style?: ViewStyle;
  dark?: boolean;
}> = ({ children, style, dark = false }) => (
  <View
    style={[
      styles.card,
      dark && styles.cardDark,
      style,
    ]}
  >
    {children}
  </View>
);

export const Pill: React.FC<{
  label: string;
  tone?: 'neutral' | 'acid' | 'bronze' | 'success' | 'warning' | 'dark';
}> = ({ label, tone = 'neutral' }) => {
  const bg = {
    neutral: palette.surfaceMuted,
    acid: palette.acid,
    bronze: palette.bronzeSoft,
    success: palette.successSoft,
    warning: palette.warningSoft,
    dark: palette.ink,
  }[tone];

  const fg = {
    neutral: palette.inkSecondary,
    acid: palette.ink,
    bronze: palette.bronze,
    success: palette.success,
    warning: palette.warning,
    dark: palette.acid,
  }[tone];

  return (
    <View style={[styles.pill, { backgroundColor: bg }]}>
      <Text style={[styles.pillText, { color: fg }]}>{label}</Text>
    </View>
  );
};

export const AppButton: React.FC<{
  label: string;
  onPress: () => void;
  variant?: 'primary' | 'acid' | 'outline' | 'danger';
  loading?: boolean;
  disabled?: boolean;
  icon?: React.ReactNode;
  style?: ViewStyle;
}> = ({
  label,
  onPress,
  variant = 'primary',
  loading = false,
  disabled = false,
  icon,
  style,
}) => {
  const reduceMotion = useReduceMotion();
  const pressScale = useRef(new Animated.Value(1)).current;

  const animatePress = (toValue: number) => {
    if (reduceMotion) return;
    Animated.spring(pressScale, {
      toValue,
      speed: 42,
      bounciness: toValue === 1 ? 5 : 0,
      useNativeDriver: true,
    }).start();
  };

  const handlePress = () => {
    if (disabled || loading) return;
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {});
    onPress();
  };

  const bg = {
    primary: palette.ink,
    acid: palette.acid,
    outline: palette.surface,
    danger: palette.dangerSoft,
  }[variant];

  const fg = {
    primary: palette.surface,
    acid: palette.ink,
    outline: palette.ink,
    danger: palette.danger,
  }[variant];

  return (
    <Animated.View style={[{ transform: [{ scale: pressScale }] }, style]}>
      <Pressable
        onPress={handlePress}
        onPressIn={() => {
          if (!disabled && !loading) animatePress(0.975);
        }}
        onPressOut={() => animatePress(1)}
        disabled={disabled || loading}
        style={[
          styles.btn,
          {
            backgroundColor: bg,
            borderColor:
              variant === 'outline'
                ? palette.borderStrong
                : variant === 'danger'
                ? '#E8C6C3'
                : 'transparent',
            opacity: disabled ? 0.5 : 1,
          },
        ]}
      >
        {loading ? (
          <ActivityIndicator size="small" color={fg} />
        ) : (
          <View style={styles.btnInner}>
            {icon}
            <Text style={[styles.btnText, { color: fg }]}>{label}</Text>
          </View>
        )}
      </Pressable>
    </Animated.View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: palette.surface,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: palette.border,
    padding: 16,
  },
  cardDark: {
    backgroundColor: palette.ink,
    borderColor: '#293829',
  },
  pill: {
    alignSelf: 'flex-start',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: radius.pill,
  },
  pillText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 11,
    letterSpacing: 0.2,
  },
  btn: {
    minHeight: 46,
    borderRadius: radius.sm,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 16,
  },
  btnInner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  btnText: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 13.5,
  },
});
