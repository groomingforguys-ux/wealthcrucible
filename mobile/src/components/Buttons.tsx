import React from 'react';
import {
  ActivityIndicator,
  StyleSheet,
  Text,
  View,
  ViewStyle,
  TextStyle,
} from 'react-native';
import { COLORS, FONTS, RADIUS } from '../theme';
import { IconArrow, IconChevron } from './Icons';
import { PressScale } from './PressScale';

// ============================================================================
// BUTTON TIER 1 — PrimaryAction
// Midnight Forest background, crisp off-white text, subtle gold chevron,
// 48–52px height, 12px corner radius.
// ============================================================================

interface PrimaryActionProps {
  label: string;
  onPress?: () => void;
  disabled?: boolean;
  loading?: boolean;
  style?: ViewStyle;
  showArrow?: boolean;
}

export const PrimaryAction: React.FC<PrimaryActionProps> = ({
  label,
  onPress,
  disabled,
  loading,
  style,
  showArrow = true,
}) => (
  <PressScale
    onPress={disabled || loading ? undefined : onPress}
    disabled={!!disabled || !!loading}
    style={[styles.primaryAction, disabled && styles.btnDisabled, loading && styles.btnDisabled, style]}
  >
    <Text style={[styles.primaryActionText, disabled && styles.textDisabled]}>
      {label}
    </Text>
    {loading ? (
      <ActivityIndicator size="small" color={COLORS.inverse} />
    ) : (
      showArrow && <IconChevron size={14} color={COLORS.goldLight} />
    )}
  </PressScale>
);

// ============================================================================
// BUTTON TIER 2 — SecondaryGhost
// Warm bone background, hairline border, dark text, subtle press.
// ============================================================================

interface SecondaryGhostProps {
  label: string;
  onPress?: () => void;
  disabled?: boolean;
  loading?: boolean;
  style?: ViewStyle;
  showArrow?: boolean;
}

export const SecondaryGhost: React.FC<SecondaryGhostProps> = ({
  label,
  onPress,
  disabled,
  loading,
  style,
  showArrow = false,
}) => (
  <PressScale
    onPress={disabled || loading ? undefined : onPress}
    disabled={!!disabled || !!loading}
    style={[styles.secondaryGhost, disabled && styles.btnDisabled, style]}
  >
    {loading ? (
      <ActivityIndicator size="small" color={COLORS.green} />
    ) : (
      <Text style={[styles.secondaryGhostText, disabled && styles.textDisabled]}>
        {label}
      </Text>
    )}
    {showArrow && <IconArrow size={14} color={COLORS.green} />}
  </PressScale>
);

// ============================================================================
// BUTTON TIER 3 — AccentGold
// Brushed Gold reserved strictly for high-conviction rebalance execution.
// ============================================================================

interface AccentGoldProps {
  label: string;
  onPress?: () => void;
  disabled?: boolean;
  loading?: boolean;
  style?: ViewStyle;
}

export const AccentGold: React.FC<AccentGoldProps> = ({
  label,
  onPress,
  disabled,
  loading,
  style,
}) => (
  <PressScale
    onPress={disabled || loading ? undefined : onPress}
    disabled={!!disabled || !!loading}
    style={[styles.accentGold, disabled && styles.btnDisabled, loading && styles.btnDisabled, style]}
  >
    {loading ? (
      <ActivityIndicator size="small" color={COLORS.inverse} />
    ) : (
      <Text style={[styles.accentGoldText, disabled && styles.textDisabled]}>
        {label}
      </Text>
    )}
  </PressScale>
);

// ============================================================================
// BUTTON TIER 4 — SegmentedPill
// Tactile timeframe and asset-filter switcher with smooth indicator.
// ============================================================================

interface SegmentedPillProps {
  options: string[];
  selectedIndex: number;
  onSelect: (index: number) => void;
  style?: ViewStyle;
}

export const SegmentedPill: React.FC<SegmentedPillProps> = ({
  options,
  selectedIndex,
  onSelect,
  style,
}) => (
  <View style={[styles.segmentedPillContainer, style]}>
    <View style={styles.segmentedPillTrack}>
      {/* Sliding indicator */}
      <View
        style={[
          styles.segmentedPillIndicator,
          {
            width: `${100 / options.length}%`,
            left: `${(selectedIndex * 100) / options.length}%`,
          },
        ]}
      />
      {options.map((option, idx) => (
        <PressScale
          key={option}
          style={[
            styles.segmentedPillOption,
            idx === selectedIndex && styles.segmentedPillOptionActive,
          ]}
          onPress={() => onSelect(idx)}
        >
          <Text
            style={[
              styles.segmentedPillOptionText,
              idx === selectedIndex
                ? styles.segmentedPillOptionTextActive
                : styles.segmentedPillOptionTextInactive,
            ]}
          >
            {option}
          </Text>
        </PressScale>
      ))}
    </View>
  </View>
);

// ============================================================================
// STYLES
// ============================================================================

const styles = StyleSheet.create({
  btnDisabled: {
    opacity: 0.45,
  },
  textDisabled: {
    opacity: 1,
  },

  /* PrimaryAction — Midnight Forest */
  primaryAction: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 7,
    minHeight: 50,
    paddingHorizontal: 20,
    backgroundColor: COLORS.green,
    borderRadius: RADIUS.md,
    borderWidth: 1,
    borderColor: COLORS.green2,
  },
  primaryActionText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    letterSpacing: 0.3,
    color: COLORS.inverse,
  },

  /* SecondaryGhost — Bone with hairline */
  secondaryGhost: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 7,
    minHeight: 48,
    paddingHorizontal: 20,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.md,
    borderWidth: 1,
    borderColor: COLORS.surfaceBorderStrong,
  },
  secondaryGhostText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    color: COLORS.green,
  },

  /* AccentGold — High-conviction execution */
  accentGold: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 7,
    minHeight: 50,
    paddingHorizontal: 20,
    backgroundColor: COLORS.gold,
    borderRadius: RADIUS.md,
    borderWidth: 1,
    borderColor: COLORS.goldDark,
  },
  accentGoldText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13.5,
    letterSpacing: 0.3,
    color: COLORS.inverse,
  },

  /* SegmentedPill — Timeframe / asset filter */
  segmentedPillContainer: {
    overflow: 'hidden',
  },
  segmentedPillTrack: {
    flexDirection: 'row',
    backgroundColor: COLORS.surfaceSoft,
    borderRadius: RADIUS.pill,
    padding: 3,
    position: 'relative',
  },
  segmentedPillIndicator: {
    position: 'absolute',
    top: 3,
    bottom: 3,
    backgroundColor: COLORS.surface,
    borderRadius: RADIUS.pill,
    shadowColor: COLORS.ink,
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.06,
    shadowRadius: 4,
    elevation: 1,
  },
  segmentedPillOption: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 8,
    paddingHorizontal: 4,
    zIndex: 1,
  },
  segmentedPillOptionActive: {},
  segmentedPillOptionText: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 12,
    letterSpacing: 0.2,
  },
  segmentedPillOptionTextActive: {
    color: COLORS.green,
  },
  segmentedPillOptionTextInactive: {
    color: COLORS.muted,
  },
});

// ============================================================================
// BACKWARD COMPATIBILITY — aliases for existing code references
// ============================================================================

export const PrimaryButton = PrimaryAction;
export const GhostButton = SecondaryGhost;
