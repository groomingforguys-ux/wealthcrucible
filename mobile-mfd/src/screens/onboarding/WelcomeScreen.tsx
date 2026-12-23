import React from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { MFD_ARN, MFD_ROLE_LABEL } from '../../lib/mfdConfig';
import { fonts, palette, radius } from '../../theme/tokens';
import { UploadIcon } from '../../components/Icons';
import { AppButton } from '../../components/Primitives';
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
      <View style={styles.brandBlock}>
        <View style={styles.logoRow}>
          <SikkaLogoMark size={34} />
          <Text style={styles.brandWord}>Sikka Wealth</Text>
        </View>
        <Text selectable style={styles.complianceSub}>
          {MFD_ROLE_LABEL} · {MFD_ARN}
        </Text>
      </View>

      <View style={styles.heroText}>
        <Text style={styles.headline}>
          Mutual fund baskets matched to how you handle risk.
        </Text>
        <Text style={styles.subline}>
          Answer seven quick suitability questions to see a Regular Growth
          mutual fund basket built around your horizon and comfort—before
          creating an account.
        </Text>
      </View>

      <View style={styles.previewCard}>
        <View style={styles.previewHeader}>
          <View>
            <Text style={styles.previewTitle}>Moderate Regular Growth Basket</Text>
            <Text style={styles.previewMeta}>
              Quarterly Drift Check · ₹0 Client Fee
            </Text>
          </View>
          <Text style={styles.previewPct}>60 / 40</Text>
        </View>

        <View style={styles.barTrack}>
          <View style={[styles.barSeg, { flex: 45, backgroundColor: palette.acid }]} />
          <View style={[styles.barSeg, { flex: 15, backgroundColor: palette.bronze }]} />
          <View style={[styles.barSeg, { flex: 40, backgroundColor: '#5B7059' }]} />
        </View>

        <View style={styles.legendRow}>
          <Text style={styles.legendItem}>45% Flexi &amp; Large Cap</Text>
          <Text style={styles.legendItem}>15% Mid Cap</Text>
          <Text style={styles.legendItem}>40% Debt &amp; Hybrid</Text>
        </View>

        <View style={styles.previewFooter}>
          <Text style={styles.previewFootText}>
            Held directly in your PAN &amp; RTA folios. Client-approved rebalancing only.
          </Text>
        </View>
      </View>

      <View style={styles.ctaBlock}>
        <AppButton
          label="Find My Mutual Fund Basket (2 min)"
          variant="acid"
          onPress={onStartQuiz}
        />
        <AppButton
          label="Check Existing Mutual Funds (CAS PDF)"
          variant="outline"
          icon={<UploadIcon size={16} color={palette.ink} />}
          onPress={onOpenCas}
        />
        <Pressable onPress={onSignIn} style={styles.signInLink}>
          <Text style={styles.signInText}>
            Already have an account?{' '}
            <Text style={styles.signInAccent}>Sign in</Text>
          </Text>
        </Pressable>
      </View>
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
    paddingTop: 22,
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
    fontFamily: fonts.serifSemiBold,
    fontSize: 22,
    color: palette.ink,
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
    fontFamily: fonts.serifSemiBold,
    fontSize: 33,
    lineHeight: 38,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sans,
    fontSize: 14,
    lineHeight: 21,
    color: palette.inkSecondary,
  },
  previewCard: {
    backgroundColor: palette.ink,
    borderRadius: radius.lg,
    padding: 20,
    gap: 14,
  },
  previewHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: 10,
  },
  previewTitle: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 20,
    color: palette.surface,
  },
  previewMeta: {
    fontFamily: fonts.sans,
    fontSize: 12,
    color: '#C7CFC6',
    marginTop: 3,
  },
  previewPct: {
    fontFamily: fonts.monoMedium,
    fontSize: 13,
    color: palette.acid,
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
  legendRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  legendItem: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    color: '#DFE5DE',
    fontVariant: ['tabular-nums'],
  },
  previewFooter: {
    borderTopWidth: 1,
    borderTopColor: '#2B3B2B',
    paddingTop: 12,
  },
  previewFootText: {
    fontFamily: fonts.sans,
    fontSize: 11.5,
    lineHeight: 16,
    color: '#B8C2B7',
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
    fontSize: 13,
    color: palette.inkSecondary,
  },
  signInAccent: {
    fontFamily: fonts.sansSemiBold,
    color: palette.ink,
    textDecorationLine: 'underline',
  },
});
