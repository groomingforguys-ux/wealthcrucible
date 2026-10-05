import { TextStyle, ViewStyle } from 'react-native';

export const COLORS = {
  cream: '#FBF9F5',
  cream2: '#F5F1EA',
  cream3: '#F0EBE1',
  green: '#18221D',
  green2: '#1C2822',
  deep: '#1B2E28',
  gold: '#B89047',
  goldHover: '#9E7A35',
  goldDark: '#96702E',
  goldLight: '#DFC894',
  goldTint: 'rgba(184,144,71,0.08)',
  goldBorder: 'rgba(184,144,71,0.30)',
  sage: '#78857E',
  sageBorder: '#C8D0C4',
  ink: '#111815',
  body: '#49544E',
  muted: '#78857E',
  dim: '#9FAAA4',
  line: 'rgba(28,35,30,0.08)',
  lineMedium: 'rgba(28,35,30,0.14)',
  surface: '#FFFFFF',
  surfaceSoft: '#F5F1EA',
  inverse: '#FAF8F5',
  inverseMuted: '#A3B0A9',
  emerald: '#108A56',
  emeraldSoft: 'rgba(16,138,86,0.08)',
  emeraldBorder: 'rgba(16,138,86,0.25)',
  danger: '#B4534A',
  dangerSoft: 'rgba(180,83,74,0.08)',

  background: '#FBF9F5',
  backgroundAlt: '#F5F1EA',
  surfaceBorder: 'rgba(28,35,30,0.08)',
  surfaceBorderStrong: 'rgba(28,35,30,0.14)',
  textPrimary: '#18221D',
  textSecondary: '#49544E',
  textMuted: '#78857E',
  textInverse: '#FAF8F5',
  accentEmerald: '#108A56',
  accentEmeraldSoft: 'rgba(16,138,86,0.08)',
  accentEmeraldBorder: 'rgba(16,138,86,0.25)',
  accentGold: '#B89047',
  accentGoldSoft: 'rgba(184,144,71,0.10)',
  accentGoldBorder: 'rgba(184,144,71,0.30)',
  accentGoldDark: '#96702E',
  navBackground: '#1B2E28',
  navBorder: 'rgba(184,144,71,0.18)',
  navInactive: '#A3B0A9',
  navActive: '#DFC894',
};

export const FONTS = {
  serif: 'Newsreader_500Medium',
  serifRegular: 'Newsreader_400Regular',
  serifItalic: 'Newsreader_400Regular_Italic',
  sans: 'Sora_400Regular',
  sansMedium: 'Sora_500Medium',
  sansSemibold: 'Sora_600SemiBold',
  sansBold: 'Sora_700Bold',
  deva: 'TiroDevanagariHindi_400Regular',
  mono: 'JetBrainsMono_500Medium',
  monoSemibold: 'JetBrainsMono_600SemiBold',
};

export const SPACING = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
};

export const RADIUS = {
  sm: 8,
  md: 12,
  lg: 18,
  xl: 24,
  pill: 9999,
};

export const SHADOW = {
  card: {
    shadowColor: '#0D1614',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 2,
  },
};

export const TYPE = {
  eyebrow: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10.5,
    letterSpacing: 2.5,
    textTransform: 'uppercase',
    color: COLORS.muted,
  } as TextStyle,
  display: {
    fontFamily: FONTS.serif,
    fontSize: 26,
    color: COLORS.green,
    letterSpacing: -0.4,
    lineHeight: 31,
  } as TextStyle,
  title: {
    fontFamily: FONTS.serif,
    fontSize: 18,
    color: COLORS.green,
    letterSpacing: -0.2,
  } as TextStyle,
  section: {
    fontFamily: FONTS.serif,
    fontSize: 16,
    color: COLORS.green,
  } as TextStyle,
  body: {
    fontFamily: FONTS.sans,
    fontSize: 13,
    color: COLORS.body,
    lineHeight: 20,
  } as TextStyle,
  caption: {
    fontFamily: FONTS.sans,
    fontSize: 11.5,
    color: COLORS.muted,
    lineHeight: 16,
  } as TextStyle,
  metric: {
    fontFamily: FONTS.serifRegular,
    fontSize: 32,
    color: COLORS.green,
    letterSpacing: -0.6,
    fontVariant: ['tabular-nums'],
  } as TextStyle,
  metricSm: {
    fontFamily: FONTS.serifRegular,
    fontSize: 16,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  } as TextStyle,
  mono: {
    fontFamily: FONTS.mono,
    fontSize: 12,
    color: COLORS.green,
    fontVariant: ['tabular-nums'],
  } as TextStyle,
  label: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 10.5,
    letterSpacing: 1.2,
    textTransform: 'uppercase',
    color: COLORS.muted,
  } as TextStyle,
  button: {
    fontFamily: FONTS.sansSemibold,
    fontSize: 13,
    letterSpacing: 0.2,
    color: COLORS.inverse,
  } as TextStyle,
};

export const CARD: ViewStyle = {
  backgroundColor: COLORS.surface,
  borderWidth: 1,
  borderColor: COLORS.line,
  borderRadius: RADIUS.lg,
  padding: SPACING.md,
  ...SHADOW.card,
};

export const PILL_BTN: ViewStyle = {
  borderRadius: RADIUS.pill,
  paddingVertical: 12,
  paddingHorizontal: 22,
  alignItems: 'center',
  justifyContent: 'center',
  flexDirection: 'row',
  gap: 7,
};
