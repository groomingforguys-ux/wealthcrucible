import React from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { MFD_ARN, MFD_ROLE_LABEL } from '../../lib/mfdConfig';
import { STAGGER_MS } from '../../lib/motion';
import { fonts, palette, radius } from '../../theme/tokens';
import { UploadIcon } from '../../components/Icons';
import { AppButton } from '../../components/Primitives';
import { FadeInView } from '../../components/Motion';
import { SikkaLogoMark } from '../../components/SikkaLogo';

interface WelcomeScreenProps {
  onStartQuiz: () => void;
  onOpenCas: () => void;
  onSignIn: () => void;
}

export const WelcomeScreen: React.FC<WelcomeScreenProps> = ({
  onStartQuiz,
  onOpenCas,
  onSignIn,
}) => {
  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <FadeInView delay={0} offsetY={8}>
        <View style={styles.brandBlock}>
          <View style={styles.logoRow}>
            <SikkaLogoMark size={32} />
            <Text style={styles.brandWord}>Sikka Wealth</Text>
          </View>
          <Text selectable style={styles.complianceSub}>
            {MFD_ROLE_LABEL} · {MFD_ARN}
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS} offsetY={12}>
        <View style={styles.heroText}>
          <Text style={styles.headline}>
            Mutual fund baskets built for your risk.
          </Text>
          <Text style={styles.subline}>
            7 quick questions. ₹0 client fee.
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 2} offsetY={14}>
        <View style={styles.previewCard}>
          <View style={styles.previewHeader}>
            <Text style={styles.previewTitle}>Moderate Basket</Text>
            <Text style={styles.previewMeta}>
              60% Equity · 40% Debt · Quarterly review
            </Text>
          </View>

          <View style={styles.barTrack}>
            <View style={[styles.barSeg, { flex: 45, backgroundColor: palette.acid }]} />
            <View style={[styles.barSeg, { flex: 15, backgroundColor: palette.bronze }]} />
            <View style={[styles.barSeg, { flex: 40, backgroundColor: '#5B7059' }]} />
          </View>

          <Text style={styles.legendLine}>
            45% Flexi &amp; Large · 15% Mid · 40% Debt &amp; Hybrid
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 3} offsetY={10}>
        <View style={styles.ctaBlock}>
          <AppButton
            label="Find my basket"
            variant="acid"
            onPress={onStartQuiz}
          />
          <AppButton
            label="Upload CAS PDF"
            variant="outline"
            icon={<UploadIcon size={16} color={palette.ink} />}
            onPress={onOpenCas}
          />
          <Pressable onPress={onSignIn} style={styles.signInLink}>
            <Text style={styles.signInText}>
              Have an account?{' '}
              <Text style={styles.signInAccent}>Sign in</Text>
            </Text>
          </Pressable>
        </View>
      </FadeInView>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: palette.bg,
  },
  content: {
    flexGrow: 1,
    paddingHorizontal: 22,
    paddingTop: 24,
    paddingBottom: 32,
    justifyContent: 'space-between',
    gap: 24,
  },
  brandBlock: {
    gap: 6,
  },
  logoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  brandWord: {
    fontFamily: fonts.displayBold,
    fontSize: 21,
    letterSpacing: -0.6,
    color: palette.ink,
  },
  complianceSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  heroText: {
    gap: 8,
  },
  headline: {
    fontFamily: fonts.displayBold,
    fontSize: 34,
    lineHeight: 38,
    letterSpacing: -1.0,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sansMedium,
    fontSize: 15,
    lineHeight: 22,
    color: palette.inkSecondary,
  },
  previewCard: {
    backgroundColor: palette.ink,
    borderRadius: radius.lg,
    padding: 20,
    gap: 14,
  },
  previewHeader: {
    gap: 4,
  },
  previewTitle: {
    fontFamily: fonts.display,
    fontSize: 22,
    letterSpacing: -0.6,
    color: palette.surface,
  },
  previewMeta: {
    fontFamily: fonts.sans,
    fontSize: 12.5,
    color: '#C7CFC6',
    fontVariant: ['tabular-nums'],
  },
  barTrack: {
    flexDirection: 'row',
    height: 10,
    borderRadius: 99,
    overflow: 'hidden',
    gap: 2,
  },
  barSeg: {
    height: '100%',
  },
  legendLine: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#DFE5DE',
    fontVariant: ['tabular-nums'],
  },
  ctaBlock: {
    gap: 11,
  },
  signInLink: {
    alignItems: 'center',
    paddingVertical: 10,
  },
  signInText: {
    fontFamily: fonts.sans,
    fontSize: 13.5,
    color: palette.inkSecondary,
  },
  signInAccent: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
    textDecorationLine: 'underline',
  },
});
