import React from 'react';
import { Image, StyleSheet, View } from 'react-native';
import { COLORS } from '../theme';

const SIKKA_LOGO = require('../../assets/sikka_logo.png');

interface MandalaMarkProps {
  size?: number;
}

export const MandalaMark: React.FC<MandalaMarkProps> = ({ size = 34 }) => {
  return (
    <View
      style={[
        styles.frame,
        {
          width: size,
          height: size,
          borderRadius: size / 2,
        },
      ]}
    >
      <Image
        source={SIKKA_LOGO}
        style={{ width: size - 2, height: size - 2, borderRadius: (size - 2) / 2 }}
        resizeMode="cover"
      />
    </View>
  );
};

const styles = StyleSheet.create({
  frame: {
    borderWidth: 1,
    borderColor: COLORS.goldBorder,
    backgroundColor: COLORS.surface,
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
});
