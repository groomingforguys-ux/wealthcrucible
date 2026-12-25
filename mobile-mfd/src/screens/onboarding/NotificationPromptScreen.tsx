import React, { useState } from 'react';
import {
  Platform,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import * as Notifications from 'expo-notifications';
import { registerPushToken } from '../../services/mfdApi';
import { STAGGER_MS } from '../../lib/motion';
import { fonts, palette, radius } from '../../theme/tokens';
import { AppButton } from '../../components/Primitives';
import { FadeInView } from '../../components/Motion';
import { SikkaLogoMark } from '../../components/SikkaLogo';

interface NotificationPromptScreenProps {
  basketName: string;
  userEmail?: string;
  onDone: () => void;
}

export const NotificationPromptScreen: React.FC<NotificationPromptScreenProps> = ({
  basketName,
  userEmail,
  onDone,
}) => {
  const [requesting, setRequesting] = useState(false);

  const handleEnable = async () => {
    setRequesting(true);
    try {
      const { status } = await Notifications.requestPermissionsAsync();
      if (status === 'granted') {
        const tokenRes = await Notifications.getExpoPushTokenAsync().catch(
          () => null
        );
        if (tokenRes?.data && userEmail) {
          void registerPushToken({
            email: userEmail,
            expoPushToken: tokenRes.data,
            platform: Platform.OS,
          });
        }
      }
    } catch {
      // Proceed gracefully if unavailable on simulator/web
    } finally {
      setRequesting(false);
      onDone();
    }
  };

  return (
    <View style={styles.screen}>
      <FadeInView delay={0}>
        <View style={styles.top}>
          <Text style={styles.headline}>Stay notified when your basket drifts.</Text>
          <Text style={styles.subline}>
            We only send calm, quarterly reminders when your mutual fund weights
            shift meaningfully from target—never daily market noise.
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 2} offsetY={16}>
        <View style={styles.mockCard}>
          <View style={styles.mockHeader}>
            <View style={styles.mockBrand}>
              <SikkaLogoMark size={20} dark />
              <Text style={styles.mockApp}>Sikka Wealth · Drift Check</Text>
            </View>
            <Text style={styles.mockTime}>now</Text>
          </View>
          <Text style={styles.mockBody}>
            Your {basketName} Basket drifted 5.4% from target. Tap to review rebalance.
          </Text>
        </View>
      </FadeInView>

      <FadeInView delay={STAGGER_MS * 3}>
        <View style={styles.actions}>
          <AppButton
            label="Enable Drift Alerts"
            variant="acid"
            loading={requesting}
            onPress={() => void handleEnable()}
          />
          <Pressable onPress={onDone} style={styles.skipBtn}>
            <Text style={styles.skipText}>Not now</Text>
          </Pressable>
        </View>
      </FadeInView>
    </View>
  );
};

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: palette.bg,
    paddingHorizontal: 22,
    paddingVertical: 32,
    justifyContent: 'space-between',
  },
  top: {
    gap: 10,
    marginTop: 24,
  },
  headline: {
    fontFamily: fonts.serifSemiBold,
    fontSize: 31,
    lineHeight: 36,
    color: palette.ink,
  },
  subline: {
    fontFamily: fonts.sans,
    fontSize: 14,
    lineHeight: 21,
    color: palette.inkSecondary,
  },
  mockCard: {
    backgroundColor: palette.surface,
    borderWidth: 1,
    borderColor: palette.borderStrong,
    borderRadius: radius.lg,
    padding: 18,
    gap: 8,
    shadowColor: palette.ink,
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.06,
    shadowRadius: 16,
    elevation: 3,
  },
  mockHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
  },
  mockBrand: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  mockApp: {
    fontFamily: fonts.sansSemiBold,
    fontSize: 12.5,
    color: palette.ink,
  },
  mockTime: {
    fontFamily: fonts.mono,
    fontSize: 11,
    color: palette.inkMuted,
  },
  mockBody: {
    fontFamily: fonts.sans,
    fontSize: 13.5,
    lineHeight: 19,
    color: palette.inkSecondary,
  },
  actions: {
    gap: 10,
  },
  skipBtn: {
    alignItems: 'center',
    paddingVertical: 12,
  },
  skipText: {
    fontFamily: fonts.sansMedium,
    fontSize: 13.5,
    color: palette.inkMuted,
  },
});
