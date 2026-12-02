import React from 'react';
import { StyleProp, StyleSheet, Text, TextStyle, View } from 'react-native';
import { useWealth } from '../../context/WealthContext';
import { TABULAR_NUMS, TOKENS } from '../../theme/tokens';
import { formatINR } from '../../utils/format';

interface MoneyTextProps {
  amount: number;
  compact?: boolean;
  signed?: boolean;
  decimals?: number;
  style?: StyleProp<TextStyle>;
  darkSurface?: boolean;
}

export const MoneyText: React.FC<MoneyTextProps> = ({
  amount,
  compact = false,
  signed = false,
  decimals,
  style,
  darkSurface = false,
}) => {
  const { isPrivacyMode } = useWealth();

  if (isPrivacyMode) {
    return (
      <View
        style={[
          styles.redactedPill,
          darkSurface && styles.redactedPillDark,
        ]}
      >
        <Text
          style={[
            styles.redactedText,
            darkSurface && styles.redactedTextDark,
            style,
          ]}
        >
          ••••••
        </Text>
      </View>
    );
  }

  return (
    <Text style={[styles.text, style]}>
      {formatINR(amount, { compact, signed, decimals })}
    </Text>
  );
};

const styles = StyleSheet.create({
  text: {
    ...TABULAR_NUMS,
  },
  redactedPill: {
    backgroundColor: TOKENS.colors.groupedFill,
    borderRadius: TOKENS.radius.pill,
    paddingHorizontal: 10,
    paddingVertical: 2,
    alignSelf: 'flex-start',
  },
  redactedPillDark: {
    backgroundColor: 'rgba(255, 255, 255, 0.14)',
  },
  redactedText: {
    color: TOKENS.colors.textSecondary,
    letterSpacing: 2,
    ...TABULAR_NUMS,
  },
  redactedTextDark: {
    color: TOKENS.colors.textInverseMuted,
  },
});
