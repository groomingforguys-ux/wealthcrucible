export const palette = {
  bg: '#F5FCEB',
  surface: '#FFFFFF',
  surfaceMuted: '#EDF5E1',
  surfaceTint: '#F5FCEB',
  ink: '#182418',
  inkSecondary: '#4E5C48',
  inkMuted: '#6F7A6D',
  acid: '#DFF264',
  acidDark: '#C9DF3F',
  bronze: '#C68B4B',
  bronzeSoft: '#F6EEE3',
  border: 'rgba(24, 36, 24, 0.09)',
  borderStrong: 'rgba(24, 36, 24, 0.16)',
  forestSoft: '#EBF2E2',
  success: '#1E6B43',
  successSoft: '#E7F3EC',
  warning: '#9A631D',
  warningSoft: '#FBF2E4',
  danger: '#A63A32',
  dangerSoft: '#FAECEB',
} as const;

export const fonts = {
  display: 'Switzer_600SemiBold',
  displayBold: 'Switzer_700Bold',
  // Legacy keys mapped strictly to Switzer (zero serif, zero mono anywhere)
  serif: 'Switzer_500Medium',
  serifMedium: 'Switzer_500Medium',
  serifSemiBold: 'Switzer_600SemiBold',
  sans: 'Switzer_400Regular',
  sansMedium: 'Switzer_500Medium',
  sansSemiBold: 'Switzer_600SemiBold',
  sansBold: 'Switzer_700Bold',
  mono: 'Switzer_500Medium',
  monoMedium: 'Switzer_600SemiBold',
} as const;

export const radius = {
  xs: 8,
  sm: 12,
  md: 16,
  lg: 22,
  pill: 999,
} as const;

export const spacing = {
  xs: 6,
  sm: 10,
  md: 16,
  lg: 20,
  xl: 28,
} as const;
