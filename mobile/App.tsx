import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import React, { useEffect, useState } from 'react';
import { Alert, Platform, StyleSheet, View } from 'react-native';

import { BottomTabBar } from './src/components/BottomTabBar';
import { Header } from './src/components/Header';
import { DiscoveryModal } from './src/modals/DiscoveryModal';
import { RebalanceModal } from './src/modals/RebalanceModal';
import { AccountScreen } from './src/screens/AccountScreen';
import { CommitteeScreen } from './src/screens/CommitteeScreen';
import { HoldingsScreen } from './src/screens/HoldingsScreen';
import { HomeScreen } from './src/screens/HomeScreen';
import { MandatesScreen } from './src/screens/MandatesScreen';
import { TaxAlphaScreen } from './src/screens/TaxAlphaScreen';
import { COLORS } from './src/theme';
import { useAppFonts } from './src/theme/fonts';
import { StackView, TabType } from './src/types';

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
        {stack === 'holdings' && (
          <HoldingsScreen hideBalances={hideBalances} onBack={() => setStack('none')} />
        )}
        {stack === 'committee' && <CommitteeScreen onBack={() => setStack('none')} />}
        {stack === 'none' && activeTab === 'home' && (
          <HomeScreen
            hideBalances={hideBalances}
            onToggleHide={() => setHideBalances((v) => !v)}
            onOpenRebalance={() => setRebalanceModalVisible(true)}
            onOpenHoldings={() => setStack('holdings')}
            rebalanceReady={activeRebalanceCount > 0}
          />
        )}
        {stack === 'none' && activeTab === 'mandate' && (
          <MandatesScreen
            onOpenDiscovery={() => setDiscoveryModalVisible(true)}
            onOpenCommittee={() => setStack('committee')}
          />
        )}
        {stack === 'none' && activeTab === 'tax' && <TaxAlphaScreen />}
        {stack === 'none' && activeTab === 'account' && (
          <AccountScreen hideByDefault={hideByDefault} onHideByDefaultChange={setHideByDefault} />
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
