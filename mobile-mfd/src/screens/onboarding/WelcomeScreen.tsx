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
import { CheckCircleIcon, UploadIcon } from '../../components/Icons';
import { AppButton } from '../../components/Primitives';
import { FadeInView } from '../../components/Motion';
import { SikkaLogo } from '../../components/SikkaLogo';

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
          <SikkaLogo />
          <Text selectable style={styles.complianceSub}>
            {MFD_ROLE_LABEL}
            {MFD_ARN ? ` · ${MFD_ARN}` : ''}
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS} offsetY={12}>
        <View style={styles.heroText}>
          <Text style={styles.headline}>
            Mutual fund baskets built for you.
          </Text>
          <Text style={styles.subline}>
            Tell us a few honest truths about your goals and timeline. We&apos;ll
            build a mutual fund basket tailored to you and keep it on track as
            markets move.
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 2} offsetY={14}>
        <View style={styles.previewCard}>
          <Text style={styles.previewTitle}>Your Custom Basket</Text>

          <View style={styles.barGroup}>
            <View style={styles.barTrack}>
              <View style={[styles.barSeg, { width: '74%', backgroundColor: palette.acid }]} />
            </View>
            <Text style={styles.barLabel}>Core Growth</Text>
          </View>

          <View style={styles.barGroup}>
            <View style={styles.barTrack}>
              <View style={[styles.barSeg, { width: '48%', backgroundColor: palette.bronze }]} />
            </View>
            <Text style={styles.barLabel}>Stability Cushion</Text>
          </View>

          <View style={styles.barGroup}>
            <View style={styles.barTrack}>
              <View style={[styles.barSeg, { width: '62%', backgroundColor: '#6D856B' }]} />
            </View>
            <Text style={styles.barLabel}>Drift-Checked SIPs</Text>
          </View>

          <View style={styles.trustRow}>
            {['₹0 client fee', 'Held in your PAN folios', 'Client-approved updates'].map(
              (fact) => (
                <View key={fact} style={styles.trustItem}>
                  <CheckCircleIcon size={13} color={palette.acid} />
                  <Text style={styles.trustText}>{fact}</Text>
                </View>
              )
            )}
          </View>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 3} offsetY={10}>
        <View style={styles.ctaBlock}>
          <AppButton
            label="Build My Basket"
            variant="acid"
            onPress={onStartQuiz}
          />
          <AppButton
            label="Upload Existing Funds (CAS PDF)"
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
  complianceSub: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: palette.inkMuted,
  },
  heroText: {
    gap: 10,
  },
  headline: {
    fontFamily: fonts.displayBold,
    fontSize: 34,
    lineHeight: 38,
    letterSpacing: -1.0,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sans,
    fontSize: 14.5,
    lineHeight: 22,
    color: palette.inkSecondary,
  },
  previewCard: {
    backgroundColor: palette.ink,
    borderRadius: radius.lg,
    padding: 20,
    gap: 13,
  },
  previewTitle: {
    fontFamily: fonts.display,
    fontSize: 21,
    letterSpacing: -0.5,
    color: palette.surface,
    marginBottom: 2,
  },
  barGroup: {
    gap: 5,
  },
  barTrack: {
    height: 8,
    borderRadius: 99,
    backgroundColor: 'rgba(255,255,255,0.12)',
    overflow: 'hidden',
  },
  barSeg: {
    height: '100%',
    borderRadius: 99,
  },
  barLabel: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: '#D4DAD2',
  },
  trustRow: {
    borderTopWidth: 1,
    borderTopColor: 'rgba(255,255,255,0.12)',
    paddingTop: 12,
    gap: 6,
  },
  trustItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 7,
  },
  trustText: {
    fontFamily: fonts.sansMedium,
    fontSize: 12,
    color: '#E5EAE3',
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
