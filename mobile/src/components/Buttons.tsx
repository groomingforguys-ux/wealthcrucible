import React from 'react';
import { StyleSheet, Text, ViewStyle } from 'react-native';
import { COLORS, FONTS, PILL_BTN } from '../theme';
import { IconArrow } from './Icons';
import { PressScale } from './PressScale';

interface BtnProps {
  label: string;
  onPress?: () => void;
  disabled?: boolean;
  style?: ViewStyle;
  showArrow?: boolean;
}

export const PrimaryButton: React.FC<BtnProps> = ({ label, onPress, disabled, style, showArrow = true }) => (
  <PressScale
    onPress={onPress}
    disabled={disabled}
    style={[styles.primary, disabled && styles.disabled, style]}
  >
    <Text style={styles.primaryText}>{label}</Text>
    {showArrow && <IconArrow size={14} color={COLORS.inverse} />}
  </PressScale>
);

export const GhostButton: React.FC<BtnProps> = ({ label, onPress, disabled, style, showArrow = false }) => (
  <PressScale onPress={onPress} disabled={disabled} style={[styles.ghost, disabled && styles.disabled, style]}>
    <Text style={styles.ghostText}>{label}</Text>
    {showArrow && <IconArrow size={14} color={COLORS.green} />}
  </PressScale>
);

const styles = StyleSheet.create({
  primary: {
    ...PILL_BTN,
    backgroundColor: COLORS.green,
    minHeight: 48,
  },
  primaryText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    letterSpacing: 0.2,
    color: COLORS.inverse,
  },
  ghost: {
    ...PILL_BTN,
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.lineMedium,
    minHeight: 48,
  },
  ghostText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
  },
  disabled: {
    opacity: 0.45,
  },
});
