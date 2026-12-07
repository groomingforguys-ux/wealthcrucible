import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import React, { useEffect, useRef } from 'react';
import { Animated, Platform, SafeAreaView, StyleSheet, View } from 'react-native';

import { FloatingTabBar } from './src/components/FloatingTabBar';
import { useWealth, WealthProvider } from './src/context/WealthContext';
import { BuildScreen } from './src/screens/BuildScreen';
import { HomeScreen } from './src/screens/HomeScreen';
import { OnboardingFlow } from './src/screens/OnboardingFlow';
import { PortfolioScreen } from './src/screens/PortfolioScreen';
import { TaxScreen } from './src/screens/TaxScreen';
import { AccountCustodySheet } from './src/sheets/AccountCustodySheet';
import { BasketDetailSheet } from './src/sheets/BasketDetailSheet';
import { CalculatorsSheet } from './src/sheets/CalculatorsSheet';
import { FundsSipSheet } from './src/sheets/FundsSipSheet';
import { HealthCheckSheet } from './src/sheets/HealthCheckSheet';
import { ImportCasSheet } from './src/sheets/ImportCasSheet';
import { InvestSheet } from './src/sheets/InvestSheet';
import { InvestorEducationSheet } from './src/sheets/InvestorEducationSheet';
import { ProfileComplianceSheet } from './src/sheets/ProfileComplianceSheet';
import { RebalanceSheet } from './src/sheets/RebalanceSheet';
import { RiskProfileSheet } from './src/sheets/RiskProfileSheet';
import { StockDetailSheet } from './src/sheets/StockDetailSheet';
import { StressTestSheet } from './src/sheets/StressTestSheet';
import { TOKENS } from './src/theme/tokens';

if (Platform.OS !== 'web') {
  SplashScreen.preventAutoHideAsync().catch(() => {});
}

const AppShell: React.FC = () => {
  const {
    activeTab,
    rebalanceSheetOpen,
    investSheetOpen,
    selectedHoldingTicker,
    stressTestSheetOpen,
    accountSheetOpen,
    selectedBasketId,
    healthCheckSheetOpen,
    riskProfileOpen,
    calculatorsOpen,
    profileOpen,
    importCasOpen,
    fundsSipOpen,
    investorEducationOpen,
  } = useWealth();

  const anySheetOpen =
    rebalanceSheetOpen ||
    investSheetOpen ||
    !!selectedHoldingTicker ||
    stressTestSheetOpen ||
    accountSheetOpen ||
    !!selectedBasketId ||
    healthCheckSheetOpen ||
    riskProfileOpen ||
    calculatorsOpen ||
    profileOpen ||
    importCasOpen ||
    fundsSipOpen ||
    investorEducationOpen;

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

  return (
    <SafeAreaView style={[styles.safeArea, anySheetOpen && styles.safeAreaDimmed]}>
      <StatusBar style="dark" />
      <View style={styles.container}>
        <Animated.View
          style={[
            styles.screenArea,
            {
              transform: [{ scale: depthScale }],
              borderRadius: anySheetOpen ? 24 : 0,
              overflow: 'hidden',
            },
          ]}
        >
          {activeTab === 'home' && <HomeScreen />}
          {activeTab === 'portfolio' && <PortfolioScreen />}
          {activeTab === 'build' && <BuildScreen />}
          {activeTab === 'tax' && <TaxScreen />}
        </Animated.View>

        <FloatingTabBar />

        <RebalanceSheet />
        <InvestSheet />
        <StockDetailSheet />
        <StressTestSheet />
        <AccountCustodySheet />
        <BasketDetailSheet />
        <HealthCheckSheet />
        <RiskProfileSheet />
        <ImportCasSheet />
        <CalculatorsSheet />
        <FundsSipSheet />
        <ProfileComplianceSheet />
        <InvestorEducationSheet />
        <OnboardingFlow />
      </View>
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
  safeArea: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
    alignItems: 'center',
  },
  safeAreaDimmed: {
    backgroundColor: '#121C0D',
  },
  container: {
    flex: 1,
    width: '100%',
    maxWidth: 430,
    backgroundColor: 'transparent',
    position: 'relative',
  },
  screenArea: {
    flex: 1,
    backgroundColor: TOKENS.colors.canvas,
  },
});
