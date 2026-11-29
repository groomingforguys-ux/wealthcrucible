import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, FONTS } from '../theme';

interface WordmarkProps {
  size?: 'sm' | 'md';
  inverse?: boolean;
}

export const Wordmark: React.FC<WordmarkProps> = ({ size = 'md', inverse = false }) => {
  const sikkaSize = size === 'sm' ? 18 : 22;
  const wealthSize = size === 'sm' ? 17 : 21;
  const color = inverse ? COLORS.inverse : COLORS.green;
  const accentColor = inverse ? COLORS.goldLight : COLORS.goldDark;

  return (
    <View style={styles.row}>
      <Text style={[styles.sikka, { fontSize: sikkaSize, color }]}>Sikka</Text>
      <Text style={[styles.wealth, { fontSize: wealthSize, color: accentColor }]}>Wealth</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'baseline',
  },
  sikka: {
    fontFamily: FONTS.serif,
    letterSpacing: -0.3,
    lineHeight: 26,
    marginRight: 4,
  },
  wealth: {
    fontFamily: FONTS.serifItalic,
    fontStyle: 'italic',
    letterSpacing: 0.2,
    lineHeight: 26,
  },
});
