import React from 'react';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

interface IconProps {
  size?: number;
  color?: string;
  strokeWidth?: number;
}

export const IconVault: React.FC<IconProps> = ({ size = 22, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Rect x={4.5} y={5} width={15} height={14} rx={2} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M8 5V4.5A1.5 1.5 0 019.5 3h5A1.5 1.5 0 0116 4.5V5" stroke={color} strokeWidth={strokeWidth} />
    <Path d="M8.5 10.5h7M8.5 14h4.5" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconDiamond: React.FC<IconProps> = ({ size = 22, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M12 3.5L20 12l-8 8.5L4 12l8-8.5z" stroke={color} strokeWidth={strokeWidth} strokeLinejoin="round" />
  </Svg>
);

export const IconTriangle: React.FC<IconProps> = ({ size = 22, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M12 4.5L20.5 19.5H3.5L12 4.5z" stroke={color} strokeWidth={strokeWidth} strokeLinejoin="round" />
  </Svg>
);

export const IconCommittee: React.FC<IconProps> = ({ size = 22, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Circle cx={12} cy={12} r={2.2} fill={color} />
    <Circle cx={12} cy={5.2} r={1.4} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={17.9} cy={8.6} r={1.4} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={17.9} cy={15.4} r={1.4} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={12} cy={18.8} r={1.4} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={6.1} cy={15.4} r={1.4} stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={6.1} cy={8.6} r={1.4} stroke={color} strokeWidth={strokeWidth} />
  </Svg>
);

export const IconLock: React.FC<IconProps> = ({ size = 22, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Rect x={6} y={10.5} width={12} height={9} rx={1.8} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M8.5 10.5V8a3.5 3.5 0 017 0v2.5" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
    <Circle cx={12} cy={15.2} r={1.1} fill={color} />
  </Svg>
);

export const IconSparkle: React.FC<IconProps> = ({ size = 12, color = 'currentColor' }) => (
  <Svg width={size} height={size} viewBox="0 0 16 16" fill="none">
    <Path d="M8 1.2L9.15 6.85 14.8 8 9.15 9.15 8 14.8 6.85 9.15 1.2 8 6.85 6.85 8 1.2z" fill={color} />
  </Svg>
);

export const IconBell: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M6.5 9.5a5.5 5.5 0 0111 0c0 5 1.5 6.5 1.5 6.5H5s1.5-1.5 1.5-6.5z"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinejoin="round"
    />
    <Path d="M10 18.5a2 2 0 004 0" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconEye: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z" stroke={color} strokeWidth={strokeWidth} />
    <Circle cx={12} cy={12} r={2.4} stroke={color} strokeWidth={strokeWidth} />
  </Svg>
);

export const IconEyeOff: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M3 3l18 18" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
    <Path d="M9.5 5.6A10.4 10.4 0 0112 5.5c6 0 9.5 6.5 9.5 6.5a16 16 0 01-3.4 3.8M6.4 7.8A16 16 0 002.5 12S6 18.5 12 18.5c1.4 0 2.7-.3 3.8-.8" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconClose: React.FC<IconProps> = ({ size = 14, color = 'currentColor', strokeWidth = 1.6 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M6 6l12 12M18 6L6 18" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconCheck: React.FC<IconProps> = ({ size = 14, color = 'currentColor', strokeWidth = 1.8 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M20 6L9 17l-5-5" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconArrow: React.FC<IconProps> = ({ size = 14, color = 'currentColor', strokeWidth = 1.6 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M5 12h14M13 6l6 6-6 6" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconShield: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M12 3.5l7.5 3v5.8c0 4.3-3 7.4-7.5 8.7-4.5-1.3-7.5-4.4-7.5-8.7V6.5L12 3.5z" stroke={color} strokeWidth={strokeWidth} strokeLinejoin="round" />
  </Svg>
);

export const IconPerson: React.FC<IconProps> = ({ size = 22, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Circle cx={12} cy={8} r={3.2} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M5.5 19.2c.8-3.2 3.3-5 6.5-5s5.7 1.8 6.5 5" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconSearch: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Circle cx={11} cy={11} r={6.5} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M16 16.5L20.5 21" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

export const IconChevron: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.6 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M14 6l-6 6 6 6" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

export const IconDoc: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M7 3.5h7.5L19 8v12.5H7V3.5z" stroke={color} strokeWidth={strokeWidth} strokeLinejoin="round" />
    <Path d="M14.5 3.5V8H19M9 12.5h6M9 16h4" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
  </Svg>
);

// ============================================================================
// Sparkline — Mini portfolio performance line, Lombard Odier style
// ============================================================================

export const IconSparkline: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M2 18 L6 15 L10 16 L14 10 L18 12 L22 6"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="none"
    />
    <Path
      d="M2 18 L6 15 L10 16 L14 10 L18 12 L22 6 L22 22 L2 22 Z"
      fill={color}
      opacity="0.08"
    />
  </Svg>
);

// ============================================================================
// Benchmark — Nifty 50 TRI comparison line, institutional style
// ============================================================================

export const IconBenchmark: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path
      d="M2 16 L7 14 L12 15 L17 9 L22 7"
      stroke={color}
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeDasharray="2 2"
      fill="none"
    />
  </Svg>
);

// ============================================================================
// Drift — Rebalance drift indicator, bidirectional arrow
// ============================================================================

export const IconDrift: React.FC<IconProps> = ({ size = 14, color = 'currentColor', strokeWidth = 1.4 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Path d="M4 12h16M16 8l4 4-4 4M8 16l-4-4 4-4" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
  </Svg>
);

// ============================================================================
// Demat — Sovereign custody indicator, individual Demat lock
// ============================================================================

export const IconDemat: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Rect x={5} y={7} width={14} height={14} rx={2} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M5 11h14" stroke={color} strokeWidth={strokeWidth} />
    <Path d="M9 15h6" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
    <Circle cx={12} cy={15} r={1.5} stroke={color} strokeWidth={strokeWidth} fill={color} />
  </Svg>
);

// ============================================================================
// LockSovereign — Custody lock, Bessemer Trust style
// ============================================================================

export const IconLockSovereign: React.FC<IconProps> = ({ size = 16, color = 'currentColor', strokeWidth = 1.5 }) => (
  <Svg width={size} height={size} viewBox="0 0 24 24" fill="none">
    <Rect x={5} y={11} width={14} height={10} rx={2} stroke={color} strokeWidth={strokeWidth} />
    <Path d="M8 11V8.5a4 4 0 018 0V11" stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" />
    <Circle cx={12} cy={16} r={1.2} fill={color} />
  </Svg>
);
