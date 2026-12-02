import React from 'react';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

export interface IconProps {
  size?: number;
  color?: string;
  strokeWidth?: number;
}

export const IconHome: React.FC<IconProps> = ({ size = 20, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M3.5 10.5L12 3.5l8.5 7v9a1.5 1.5 0 01-1.5 1.5h-4.5v-6h-5v6H5a1.5 1.5 0 01-1.5-1.5v-9z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinejoin="round"
    />
  </Svg>
);

export const IconPie: React.FC<IconProps> = ({ size = 20, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M12 3a9 9 0 109 9h-9V3z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <Path
      d="M15.5 3.7A8.98 8.98 0 0120.3 8.5H15.5V3.7z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </Svg>
);

export const IconLayers: React.FC<IconProps> = ({ size = 20, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M12 3.5L3.5 8 12 12.5 20.5 8 12 3.5z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinejoin="round"
    />
    <Path
      d="M3.5 12L12 16.5 20.5 12"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <Path
      d="M3.5 16L12 20.5 20.5 16"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </Svg>
);

export const IconReceipt: React.FC<IconProps> = ({ size = 20, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M6 3.5h12v17l-2.5-1.5-2.5 1.5-2.5-1.5L8 20.5 6 19.5V3.5z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinejoin="round"
    />
    <Path d="M9 8.5h6M9 12.5h4" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconEye: React.FC<IconProps> = ({ size = 18, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"
      stroke={color}
      strokeWidth={strokeWidth}
    />
    <Circle cx={12} cy={12} r={2.5} stroke={color} strokeWidth={strokeWidth} />
  </Svg>
);

export const IconEyeOff: React.FC<IconProps> = ({ size = 18, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M3 3l18 18" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
    <Path
      d="M9.5 5.6A10.4 10.4 0 0112 5.5c6 0 9.5 6.5 9.5 6.5a16 16 0 01-3.4 3.8M6.4 7.8A16 16 0 002.5 12S6 18.5 12 18.5c1.4 0 2.7-.3 3.8-.8"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
    />
  </Svg>
);

export const IconArrowRight: React.FC<IconProps> = ({ size = 16, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M5 12h14M13 6l6 6-6 6"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </Svg>
);

export const IconChevronRight: React.FC<IconProps> = ({ size = 16, color = '#8A9685', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M9 6l6 6-6 6" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconCheck: React.FC<IconProps> = ({ size = 16, color = '#0D9468', strokeWidth = 2 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M20 6L9 17l-5-5" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconClose: React.FC<IconProps> = ({ size = 16, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M6 6l12 12M18 6L6 18" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconSearch: React.FC<IconProps> = ({ size = 16, color = '#8A9685', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Circle cx={11} cy={11} r={6.5} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M16 16l4.5 4.5" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconShield: React.FC<IconProps> = ({ size = 18, color = '#0D9468', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M12 3l7.5 3v5.5c0 4.5-3.2 8.4-7.5 9.5-4.3-1.1-7.5-5-7.5-9.5V6L12 3z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinejoin="round"
    />
    <Path d="M9 12l2 2 4-4" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconLock: React.FC<IconProps> = ({ size = 16, color = '#5B6955', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Rect x={5} y={10.5} width={14} height={9.5} rx={2} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M8 10.5V7.5a4 4 0 018 0v3" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconPlus: React.FC<IconProps> = ({ size = 16, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M12 5v14M5 12h14" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconDownload: React.FC<IconProps> = ({ size = 16, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M12 4v11m0 0l-4-4m4 4l4-4M5 19.5h14"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </Svg>
);

export const IconFaceId: React.FC<IconProps> = ({ size = 20, color = '#192811', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M4 8V5.5A1.5 1.5 0 015.5 4H8M16 4h2.5A1.5 1.5 0 0120 5.5V8M4 16v2.5A1.5 1.5 0 005.5 20H8M16 20h2.5a1.5 1.5 0 001.5-1.5V16"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
    />
    <Path d="M9 9.5v1.5M15 9.5v1.5M12 9.5v3.5h-1M9 15.5c.8.9 1.9 1.3 3 1.3s2.2-.4 3-1.3" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconSliders: React.FC<IconProps> = ({ size = 18, color = '#16230F', strokeWidth = 1.75 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M4 7h10M18 7h2M4 12h4M12 12h8M4 17h12M20 17h0" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
    <Circle cx={16} cy={7} r={2} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={10} cy={12} r={2} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={18} cy={17} r={2} stroke={color} strokeWidth={strokeWidth} />
  </Svg>
);
