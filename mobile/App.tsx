import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import React, { useEffect, useState } from 'react';
import { Alert, Platform, StyleSheet, View } from 'react-native';

import { BottomTabBar } from './src/components/BottomTabBar';
import { Header } from './src/components/Header';
import { DiscoveryModal } from './src/modals/DiscoveryModal';
import { RebalanceModal } from './src/modals/RebalanceModal';
import { CommitteeScreen } from './src/screens/CommitteeScreen';
import { HoldingsScreen } from './src/screens/HoldingsScreen';
import { HomeScreen } from './src/screens/HomeScreen';
import { PersonaliseScreen } from './src/screens/PersonaliseScreen';
import { TaxAlphaScreen } from './src/screens/TaxAlphaScreen';
import { COLORS } from './src/theme';
import { useAppFonts } from './src/theme/fonts';
import { PersonaliseResult, PortfolioMode, StackView, TabType } from './src/types';

if (Platform.OS !== 'web') {
  SplashScreen.preventAutoHideAsync().catch(() => {});
}

export default function App() {
  const [fontsLoaded] = useAppFonts();
  const [activeTab, setActiveTab] = useState<TabType>('home');
  const [stack, setStack] = useState<StackView>('none');
  const [rebalanceModalVisible, setRebalanceModalVisible] = useState(false);
  const [discoveryModalVisible, setDiscoveryModalVisible] = useState(false);
  const [activeRebalanceCount, setActiveRebalanceCount] = useState(1);
  const [hideByDefault, setHideByDefault] = useState(false);
  const [hideBalances, setHideBalances] = useState(false);

  // Honest Setup / Simulation / Personalised state (no fake default Demat balance)
  const [mode, setMode] = useState<PortfolioMode>('setup');
  const [excludedTickers, setExcludedTickers] = useState<string[]>(['TCS', 'INFY']);
  const [personalised, setPersonalised] = useState<PersonaliseResult | null>(null);

  useEffect(() => {
    if (fontsLoaded && Platform.OS !== 'web') {
      SplashScreen.hideAsync().catch(() => {});
    }
  }, [fontsLoaded]);

  useEffect(() => {
    setHideBalances(hideByDefault);
  }, [hideByDefault]);

  const handleTabChange = (tab: TabType) => {
    setStack('none');
    setActiveTab(tab);
  };

  const handleToggleSimulation = () => {
    setMode((prev) => (prev === 'simulation' ? (personalised ? 'personalised' : 'setup') : 'simulation'));
  };

  const handleApplyPersonalised = (result: PersonaliseResult) => {
    setPersonalised(result);
    setMode('personalised');
    setStack('none');
    setActiveTab('home');
  };

  const handleRebalanceExecuted = () => {
    setRebalanceModalVisible(false);
    setActiveRebalanceCount(0);
  };

  const handleMandateAssigned = (mandateName: string) => {
    Alert.alert(
      'Mandate Updated',
      `Your active mandate has been updated to ${mandateName}. Rebalancing constraints and cadence have been adjusted in the quant engine.`
    );
  };

  if (!fontsLoaded && Platform.OS !== 'web') {
    return null;
  }

  const showTabs = stack === 'none';

  return (
    <View style={styles.safeArea}>
      <StatusBar style="dark" />

      <Header
        hasAlert={activeRebalanceCount > 0}
        onOpenNotifications={() => setRebalanceModalVisible(true)}
      />

      <View style={styles.contentArea}>
        {stack === 'committee' && <CommitteeScreen onBack={() => setStack('none')} />}
        {stack === 'none' && activeTab === 'home' && (
          <HomeScreen
            hideBalances={hideBalances}
            onToggleHide={() => setHideBalances((v) => !v)}
            mode={mode}
            onToggleSimulation={handleToggleSimulation}
            onOpenPersonalise={() => setActiveTab('personalise')}
            onOpenCustody={() => setActiveTab('custody')}
            onOpenRebalance={() => setRebalanceModalVisible(true)}
            onOpenPortfolio={() => setActiveTab('portfolio')}
            personalised={personalised}
            rebalanceReady={activeRebalanceCount > 0}
          />
        )}
        {stack === 'none' && activeTab === 'portfolio' && (
          <HoldingsScreen
            hideBalances={hideBalances}
            excludedTickers={excludedTickers}
            personalised={personalised}
          />
        )}
        {stack === 'none' && activeTab === 'personalise' && (
          <PersonaliseScreen
            excludedTickers={excludedTickers}
            onExcludedTickersChange={setExcludedTickers}
            onApplyPersonalised={handleApplyPersonalised}
            onOpenCommittee={() => setStack('committee')}
          />
        )}
        {stack === 'none' && activeTab === 'custody' && (
          <TaxAlphaScreen
            hideByDefault={hideByDefault}
            onHideByDefaultChange={setHideByDefault}
          />
        )}
      </View>

      {showTabs && (
        <BottomTabBar
          activeTab={activeTab}
          onTabChange={handleTabChange}
          rebalanceCount={activeRebalanceCount}
        />
      )}

      <RebalanceModal
        visible={rebalanceModalVisible}
        onClose={() => setRebalanceModalVisible(false)}
        onExecuted={handleRebalanceExecuted}
      />

      <DiscoveryModal
        visible={discoveryModalVisible}
        onClose={() => setDiscoveryModalVisible(false)}
        onMandateAssigned={handleMandateAssigned}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: COLORS.cream,
  },
  contentArea: {
    flex: 1,
  },
});
