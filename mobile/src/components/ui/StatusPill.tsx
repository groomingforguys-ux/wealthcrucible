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
    <View style={[styles.pill, { backgroundColor: toneStyles.bg }]}>
      <Text style={[styles.label, { color: toneStyles.fg }]} numberOfLines={1}>
        {label}
      </Text>
    </View>
  );
};

const TONE_MAP: Record<StatusTone, { bg: string; fg: string }> = {
  emerald: { bg: TOKENS.colors.emeraldSoft, fg: TOKENS.colors.emerald },
  amber: { bg: TOKENS.colors.amberSoft, fg: TOKENS.colors.amber },
  red: { bg: TOKENS.colors.redSoft, fg: TOKENS.colors.red },
  neutral: { bg: TOKENS.colors.groupedFill, fg: TOKENS.colors.textSecondary },
  dark: { bg: TOKENS.colors.darkCard, fg: TOKENS.colors.chartreuse },
};

const styles = StyleSheet.create({
  pill: {
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: TOKENS.radius.pill,
    alignSelf: 'flex-start',
  },
  label: {
    fontSize: 11,
    fontWeight: '600',
    ...TABULAR_NUMS,
  },
});
