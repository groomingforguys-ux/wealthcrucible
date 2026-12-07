import { Platform, TextStyle, ViewStyle } from 'react-native';

export const TOKENS = {
  colors: {
    canvas: '#FFFFFF',
    card: '#FFFFFF',
    cardBorder: '#EAECEF',
    groupedFill: '#F5F6F8',
    pillFill: '#F0F2F5',
    darkCard: '#142010',
    darkCardBorder: 'rgba(184, 233, 112, 0.16)',

    textPrimary: '#111815',
    textSecondary: '#5A655D',
    textTertiary: '#636E66',
    textInverse: '#FFFFFF',
    textInverseMuted: 'rgba(255, 255, 255, 0.72)',

    // Dark-Surface Highlight ONLY — never place directly on white
    chartreuse: '#B8E970',

    emerald: '#0B8A5E',
    emeraldSoft: '#E8F6F0',
    emeraldBorder: '#C9DFB3',

    amber: '#B45309',
    amberSoft: '#FEF3C7',
    amberBorder: '#F3D299',
    gold: '#B45309',

    red: '#D92D20',
    redSoft: '#FEE4E2',

    divider: '#ECEEF2',
    overlay: 'rgba(17, 24, 21, 0.44)',
    glassBar: 'rgba(255, 255, 255, 0.94)',
    glassBorder: '#E5E8EC',
    specularEdge: 'rgba(255, 255, 255, 0.90)',
  },

  radius: {
    sm: 8,
    md: 12,
    lg: 14,
    card: 16,
    sheet: 24,
    pill: 10,
  },

  spacing: {
    xs: 4,
    sm: 8,
    md: 12,
    lg: 16,
    screen: 20,
    xl: 24,
    xxl: 32,
  },

  // Astryx-aligned control height & border semantics
  size: {
    elementSm: 32,
    elementMd: 40,
    elementLg: 48,
  },

  fontFamily: {
    regular: Platform.select({
      ios: 'System',
      android: 'sans-serif',
      default: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", sans-serif',
    }) as string,
    medium: Platform.select({
      ios: 'System',
      android: 'sans-serif-medium',
      default: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", sans-serif',
    }) as string,
    semibold: Platform.select({
      ios: 'System',
      android: 'sans-serif-medium',
      default: '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", sans-serif',
    }) as string,
    bold: Platform.select({
      ios: 'System',
      android: 'sans-serif-bold',
      default: '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", sans-serif',
    }) as string,
  },
} as const;

export const CARD_SHADOW: ViewStyle = Platform.select({
  ios: {
    shadowColor: '#192811',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.04,
    shadowRadius: 20,
  },
  android: {
    elevation: 2,
  },
  default: {
    shadowColor: '#192811',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.04,
    shadowRadius: 20,
  },
}) as ViewStyle;

export const TABULAR_NUMS: TextStyle = {
  fontVariant: ['tabular-nums'],
};

/**
 * Apple WWDC25 corner concentricity: R_inner = max(8, R_outer - inset).
 */
export function concentricRadius(outerRadius: number, inset: number): number {
  return Math.max(8, outerRadius - inset);
}

export const WEB_GLASS_STYLE: ViewStyle =
  Platform.OS === 'web'
    ? ({
        backdropFilter: 'blur(24px) saturate(180%)',
        WebkitBackdropFilter: 'blur(24px) saturate(180%)',
      } as unknown as ViewStyle)
    : {};

export const TYPOGRAPHY: Record<string, TextStyle> = {
  heroBalance: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 38,
    lineHeight: 44,
    fontWeight: '700',
    letterSpacing: -1.3,
    color: TOKENS.colors.textPrimary,
    ...TABULAR_NUMS,
  },
  screenTitle: {
    fontFamily: TOKENS.fontFamily.bold,
    fontSize: 26,
    lineHeight: 32,
    fontWeight: '700',
    letterSpacing: -0.78,
    color: TOKENS.colors.textPrimary,
  },
  sectionTitle: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 17,
    lineHeight: 22,
    fontWeight: '600',
    letterSpacing: -0.35,
    color: TOKENS.colors.textPrimary,
  },
  cardTitle: {
    fontFamily: TOKENS.fontFamily.semibold,
    fontSize: 15,
    lineHeight: 20,
    fontWeight: '600',
    letterSpacing: -0.2,
    color: TOKENS.colors.textPrimary,
  },
  body: {
    fontFamily: TOKENS.fontFamily.regular,
    fontSize: 14,
    lineHeight: 20,
    fontWeight: '400',
    color: TOKENS.colors.textPrimary,
  },
  sublabel: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    lineHeight: 16,
    fontWeight: '500',
    color: TOKENS.colors.textSecondary,
  },
  caption: {
    fontFamily: TOKENS.fontFamily.medium,
    fontSize: 12,
    lineHeight: 16,
    fontWeight: '500',
    color: TOKENS.colors.textTertiary,
  },
};
