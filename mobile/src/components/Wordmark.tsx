import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, FONTS } from '../theme';

interface WordmarkProps {
  size?: 'sm' | 'md';
  inverse?: boolean;
}

export const Wordmark: React.FC<WordmarkProps> = ({ size = 'md', inverse = false }) => {
  const saptSize = size === 'sm' ? 18 : 22;
  const alphaSize = size === 'sm' ? 17 : 21;
  const color = inverse ? COLORS.inverse : COLORS.green;

  return (
    <View style={styles.row}>
      <Text style={[styles.sapt, { fontSize: saptSize, color }]}>सप्त</Text>
      <Text style={[styles.alpha, { fontSize: alphaSize, color }]}>Alpha</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'baseline',
  },
  sapt: {
    fontFamily: FONTS.deva,
    letterSpacing: 0,
    lineHeight: 26,
    marginRight: 1,
  },
  alpha: {
    fontFamily: FONTS.serifItalic,
    fontStyle: 'italic',
    letterSpacing: 0.25,
    lineHeight: 26,
    marginLeft: 3,
  },
});
