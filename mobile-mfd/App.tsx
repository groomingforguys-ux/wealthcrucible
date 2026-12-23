import React, { useEffect } from 'react';
import {
  ActivityIndicator,
  SafeAreaView,
  StyleSheet,
  View,
} from 'react-native';
import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import {
  useFonts,
  Newsreader_400Regular,
  Newsreader_500Medium,
  Newsreader_600SemiBold,
} from '@expo-google-fonts/newsreader';
import {
  Sora_400Regular,
  Sora_500Medium,
  Sora_600SemiBold,
  Sora_700Bold,
} from '@expo-google-fonts/sora';
import {
  JetBrainsMono_400Regular,
  JetBrainsMono_500Medium,
} from '@expo-google-fonts/jetbrains-mono';
import { MfdProvider, useMfd } from './src/context/MfdContext';
import { BottomTabBar } from './src/components/BottomTabBar';
import { HomeScreen } from './src/screens/HomeScreen';
import { BasketsScreen } from './src/screens/BasketsScreen';
import { PortfolioScreen } from './src/screens/PortfolioScreen';
import { AccountScreen } from './src/screens/AccountScreen';
import { CasUploadModal } from './src/sheets/CasUploadModal';
import { RiskProfileModal } from './src/sheets/RiskProfileModal';
import { BasketRequestSheet } from './src/sheets/BasketRequestSheet';
import { palette } from './src/theme/tokens';

SplashScreen.preventAutoHideAsync().catch(() => {});

const AppShell: React.FC = () => {
  const { ready, activeTab } = useMfd();

  if (!ready) {
    return (
      <View style={styles.loader}>
        <ActivityIndicator size="small" color={palette.ink} />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.root}>
      <StatusBar style="dark" />
      <View style={styles.body}>
        {activeTab === 'home' && <HomeScreen />}
        {activeTab === 'baskets' && <BasketsScreen />}
        {activeTab === 'portfolio' && <PortfolioScreen />}
        {activeTab === 'account' && <AccountScreen />}
      </View>
      <BottomTabBar />
      <CasUploadModal />
      <RiskProfileModal />
      <BasketRequestSheet />
    </SafeAreaView>
  );
};

export default function App() {
  const [fontsLoaded, fontError] = useFonts({
    Newsreader_400Regular,
    Newsreader_500Medium,
    Newsreader_600SemiBold,
    Sora_400Regular,
    Sora_500Medium,
    Sora_600SemiBold,
    Sora_700Bold,
    JetBrainsMono_400Regular,
    JetBrainsMono_500Medium,
  });

  useEffect(() => {
    if (fontsLoaded || fontError) {
      SplashScreen.hideAsync().catch(() => {});
    }
  }, [fontsLoaded, fontError]);

  if (!fontsLoaded && !fontError) {
    return (
      <View style={styles.loader}>
        <ActivityIndicator size="small" color={palette.ink} />
      </View>
    );
  }

  return (
    <MfdProvider>
      <AppShell />
    </MfdProvider>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: palette.bg,
  },
  body: {
    flex: 1,
  },
  loader: {
    flex: 1,
    backgroundColor: palette.bg,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
