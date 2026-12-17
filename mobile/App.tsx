import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import React, { useEffect, useRef } from 'react';
import { Animated, Platform, SafeAreaView, StyleSheet, View } from 'react-native';

import { FloatingTabBar } from './src/components/FloatingTabBar';
import { useWealth, WealthProvider } from './src/context/WealthContext';
import { BuildScreen } from './src/screens/BuildScreen';
import { HomeScreen } from './src/screens/HomeScreen';
import { PortfolioScreen } from './src/screens/PortfolioScreen';
import { TaxScreen } from './src/screens/TaxScreen';
import { AccountCustodySheet } from './src/sheets/AccountCustodySheet';
import { BasketDetailSheet } from './src/sheets/BasketDetailSheet';
import { TOKENS } from './src/theme/tokens';

if (Platform.OS !== 'web') {
  SplashScreen.preventAutoHideAsync().catch(() => {});
}

const AppShell: React.FC = () => {
  const { activeTab, accountSheetOpen, selectedBasketSlug } = useWealth();
  const anySheetOpen = accountSheetOpen || !!selectedBasketSlug;
  const depthScale = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    if (Platform.OS !== 'web') {
      SplashScreen.hideAsync().catch(() => {});
    }
  }, []);

  useEffect(() => {
    Animated.spring(depthScale, {
      toValue: anySheetOpen ? 0.96 : 1,
      stiffness: 320,
      damping: 30,
      mass: 0.85,
      useNativeDriver: true,
    }).start();
  }, [anySheetOpen, depthScale]);

  const renderScreen = () => {
    switch (activeTab) {
      case 'home':
        return <HomeScreen />;
      case 'portfolio':
        return <PortfolioScreen />;
      case 'build':
        return <BuildScreen />;
      case 'tax':
        return <TaxScreen />;
      default:
        return <HomeScreen />;
    }
  };

  return (
    <SafeAreaView style={styles.root}>
      <StatusBar style="dark" />
      <Animated.View style={[styles.stage, { transform: [{ scale: depthScale }] }]}>
        <View style={styles.screen}>{renderScreen()}</View>
      </Animated.View>
      <FloatingTabBar />
      <BasketDetailSheet />
      <AccountCustodySheet />
    </SafeAreaView>
  );
};

export default function App() {
  return (
    <WealthProvider>
      <AppShell />
    </WealthProvider>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: TOKENS.colors.groupedFill,
  },
  stage: {
    flex: 1,
  },
  screen: {
    flex: 1,
  },
});
