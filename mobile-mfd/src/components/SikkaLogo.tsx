import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Path } from 'react-native-svg';
import { fonts, palette } from '../theme/tokens';

/**
 * Sikka Wealth Official Exponential Compounding Emblem:
 * Matches web/src/components/SikkaLogo.tsx pixel-for-pixel (viewBox 0 0 64 64).
 */
export const SikkaLogoMark: React.FC<{ size?: number; dark?: boolean }> = ({
  size = 28,
  dark = false,
}) => {
  const baseFill = dark ? '#FFFFFF' : '#182418';
  const accentFill = dark ? '#DFF264' : '#C68B4B';

  return (
    <Svg width={size} height={size} viewBox="0 0 64 64" fill="none">
      {/* Top Breakout Compounding Curve */}
      <Path
        d="M 8 24.5 L 15 24.5 C 30 24.5 41 18.5 48.8 7.6 L 55.6 11.4 C 46.6 24.4 33.4 32.5 15 32.5 L 8 32.5 Z"
        fill={accentFill}
      />
      {/* Middle Ascending Pillar */}
      <Path
        d="M 8 36.5 L 15.5 36.5 C 32.5 36.5 43.2 30.8 50.2 21.8 L 56.4 26.6 C 48.2 37.2 35.6 44.5 15.5 44.5 L 8 44.5 Z"
        fill={baseFill}
      />
      {/* Bottom Foundation Pillar */}
      <Path
        d="M 8 48.5 L 16 48.5 C 34 48.5 44.8 43.2 51.2 35.6 L 57.0 40.8 C 49.4 49.8 36.8 56.5 16 56.5 L 8 56.5 Z"
        fill={baseFill}
      />
    </Svg>
  );
};

interface SikkaLogoProps {
  size?: number;
  showWordmark?: boolean;
  darkSurface?: boolean;
}

export const SikkaLogo: React.FC<SikkaLogoProps> = ({
  size = 28,
  showWordmark = true,
  darkSurface = false,
}) => {
  return (
    <View style={styles.row}>
      <SikkaLogoMark size={size} dark={darkSurface} />
      {showWordmark ? (
        <View style={styles.wordmark}>
          <Text
            style={[
              styles.sikka,
              { color: darkSurface ? '#FFFFFF' : palette.ink },
            ]}
          >
            Sikka
          </Text>
          <Text
            style={[
              styles.wealth,
              { color: darkSurface ? '#D4DAD2' : palette.inkSecondary },
            ]}
          >
            Wealth
          </Text>
        </View>
      ) : null}
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  wordmark: {
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 4,
  },
  sikka: {
    fontFamily: fonts.sansBold,
    fontSize: 19.5,
    letterSpacing: -0.6,
  },
  wealth: {
    fontFamily: fonts.sans,
    fontSize: 18,
    letterSpacing: -0.25,
  },
});

export default SikkaLogo;
