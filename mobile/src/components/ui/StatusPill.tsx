import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { TABULAR_NUMS, TOKENS } from '../../theme/tokens';

export type StatusTone = 'emerald' | 'amber' | 'red' | 'neutral' | 'dark';

interface StatusPillProps {
  label: string;
  tone?: StatusTone;
}

export const StatusPill: React.FC<StatusPillProps> = ({ label, tone = 'neutral' }) => {
  const toneStyles = TONE_MAP[tone];
  return (
    <View style={[styles.pill, { borderLeftColor: toneStyles.fg }]}>
      <Text style={[styles.label, { color: toneStyles.fg }]} numberOfLines={1}>
        {label}
      </Text>
    </View>
  );
};

const TONE_MAP: Record<StatusTone, { bg: string; fg: string }> = {
  emerald: { bg: 'transparent', fg: TOKENS.colors.emerald },
  amber: { bg: 'transparent', fg: TOKENS.colors.amber },
  red: { bg: 'transparent', fg: TOKENS.colors.red },
  neutral: { bg: 'transparent', fg: TOKENS.colors.textSecondary },
  dark: { bg: 'transparent', fg: TOKENS.colors.textPrimary },
};

const styles = StyleSheet.create({
  pill: {
    paddingLeft: 7,
    paddingVertical: 1,
    borderLeftWidth: 2,
    alignSelf: 'flex-start',
  },
  label: {
    fontSize: 11,
    fontWeight: '700',
    letterSpacing: 0.2,
    ...TABULAR_NUMS,
  },
});
