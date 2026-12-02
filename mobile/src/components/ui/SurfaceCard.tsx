import React from 'react';
import { StyleProp, StyleSheet, View, ViewStyle } from 'react-native';
import { CARD_SHADOW, TOKENS } from '../../theme/tokens';

interface SurfaceCardProps {
  children: React.ReactNode;
  variant?: 'elevated' | 'grouped' | 'dark';
  padding?: number;
  style?: StyleProp<ViewStyle>;
}

export const SurfaceCard: React.FC<SurfaceCardProps> = ({
  children,
  variant = 'elevated',
  padding = 18,
  style,
}) => {
  return (
    <View
      style={[
        styles.base,
        variant === 'elevated' && styles.elevated,
        variant === 'grouped' && styles.grouped,
        variant === 'dark' && styles.dark,
        { padding },
        style,
      ]}
    >
      {children}
    </View>
  );
};

const styles = StyleSheet.create({
  base: {
    borderRadius: TOKENS.radius.card,
  },
  elevated: {
    backgroundColor: TOKENS.colors.card,
    borderWidth: 1,
    borderColor: TOKENS.colors.cardBorder,
    ...CARD_SHADOW,
  },
  grouped: {
    backgroundColor: TOKENS.colors.groupedFill,
  },
  dark: {
    backgroundColor: TOKENS.colors.darkCard,
    borderWidth: 1,
    borderColor: TOKENS.colors.darkCardBorder,
  },
});
