import React from 'react';
import Svg, { Path, Rect } from 'react-native-svg';
import { palette } from '../theme/tokens';

export const SikkaLogoMark: React.FC<{ size?: number; dark?: boolean }> = ({
  size = 32,
  dark = false,
}) => {
  if (dark) {
    return (
      <Svg width={size} height={size} viewBox="0 0 64 64" fill="none">
        <Rect width="64" height="64" rx="16" fill={palette.ink} />
        <Path
          d="M 8 24.5 L 15 24.5 C 30 24.5 41 18.5 48.8 7.6 L 55.6 11.4 C 46.6 24.4 33.4 32.5 15 32.5 L 8 32.5 Z"
          fill={palette.acid}
          transform="translate(6, 5) scale(0.82)"
        />
        <Path
          d="M 8 36.5 L 15.5 36.5 C 32.5 36.5 43.2 30.8 50.2 21.8 L 56.4 26.6 C 48.2 37.2 35.6 44.5 15.5 44.5 L 8 44.5 Z"
          fill={palette.surface}
          transform="translate(6, 5) scale(0.82)"
        />
        <Path
          d="M 8 48.5 L 16 48.5 C 34 48.5 44.8 43.2 51.2 35.6 L 57.0 40.8 C 49.4 49.8 36.8 56.5 16 56.5 L 8 56.5 Z"
          fill={palette.surface}
          transform="translate(6, 5) scale(0.82)"
        />
      </Svg>
    );
  }
  return (
    <Svg width={size} height={size} viewBox="0 0 64 64" fill="none">
      <Path
        d="M 8 24.5 L 15 24.5 C 30 24.5 41 18.5 48.8 7.6 L 55.6 11.4 C 46.6 24.4 33.4 32.5 15 32.5 L 8 32.5 Z"
        fill={palette.bronze}
      />
      <Path
        d="M 8 36.5 L 15.5 36.5 C 32.5 36.5 43.2 30.8 50.2 21.8 L 56.4 26.6 C 48.2 37.2 35.6 44.5 15.5 44.5 L 8 44.5 Z"
        fill={palette.ink}
      />
      <Path
        d="M 8 48.5 L 16 48.5 C 34 48.5 44.8 43.2 51.2 35.6 L 57.0 40.8 C 49.4 49.8 36.8 56.5 16 56.5 L 8 56.5 Z"
        fill={palette.ink}
      />
    </Svg>
  );
};
