import React from 'react';
import { StyleSheet, Text } from 'react-native';
import { COLORS, FONTS } from '../theme';
import { IconChevron } from './Icons';
import { PressScale } from './PressScale';

interface BackRowProps {
  label: string;
  onPress: () => void;
}

export const BackRow: React.FC<BackRowProps> = ({ label, onPress }) => (
  <PressScale style={styles.row} onPress={onPress}>
    <IconChevron size={16} color={COLORS.green} />
    <Text style={styles.label}>{label}</Text>
  </PressScale>
);

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    minHeight: 44,
    marginBottom: 4,
    alignSelf: 'flex-start',
  },
  label: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13,
    color: COLORS.green,
  },
});
