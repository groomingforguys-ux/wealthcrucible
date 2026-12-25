import React, { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Modal,
  StyleSheet,
  View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import * as SplashScreen from 'expo-splash-screen';
import { useFonts } from 'expo-font';
import { MfdProvider, useMfd } from './src/context/MfdContext';
import { computeSuitabilityResult } from './src/lib/mfdConfig';
import { BottomTabBar } from './src/components/BottomTabBar';
import { FadeInView } from './src/components/Motion';
import { SikkaSplashIntro } from './src/components/SikkaSplashIntro';
import { HomeScreen } from './src/screens/HomeScreen';
import { BasketsScreen } from './src/screens/BasketsScreen';
import { PortfolioScreen } from './src/screens/PortfolioScreen';
import { AccountScreen } from './src/screens/AccountScreen';
import { WelcomeScreen } from './src/screens/onboarding/WelcomeScreen';
import { SuitabilityQuizScreen } from './src/screens/onboarding/SuitabilityQuizScreen';
import { CraftingBasketScreen } from './src/screens/onboarding/CraftingBasketScreen';
import { BasketRevealScreen } from './src/screens/onboarding/BasketRevealScreen';
import { SaveBasketAuthScreen } from './src/screens/onboarding/SaveBasketAuthScreen';
import { NotificationPromptScreen } from './src/screens/onboarding/NotificationPromptScreen';
import { CasUploadModal } from './src/sheets/CasUploadModal';
import { BasketRequestSheet } from './src/sheets/BasketRequestSheet';
import { palette } from './src/theme/tokens';

SplashScreen.preventAutoHideAsync().catch(() => {});

const AppShell: React.FC = () => {
  const {
    ready,
    onboardingStage,
    setOnboardingStage,
    suitabilityDraft,
    updateSuitabilityDraft,
    saveRiskProfile,
    session,
    setSession,
    completeOnboardingFlow,
    activeTab,
    setActiveTab,
    setCasModalOpen,
    riskModalOpen,
    setRiskModalOpen,
    assignedBasket,
  } = useMfd();
  const [showSplash, setShowSplash] = useState(true);

  if (!ready) {
    return (
      <View style={styles.loader}>
        <ActivityIndicator size="small" color={palette.ink} />
      </View>
    );
  }

  const splashOverlay = showSplash ? (
    <SikkaSplashIntro onFinish={() => setShowSplash(false)} />
  ) : null;

  const persistSuitabilityResult = async (finalDraft: typeof suitabilityDraft) => {
    updateSuitabilityDraft(finalDraft);
    const result = computeSuitabilityResult(finalDraft);
    await saveRiskProfile({
      basketId: result.basketId,
      score: result.score,
      horizonLabel: result.horizonLabel,
      drawdownComfortLabel: result.drawdownLabel,
      completedAt: new Date().toLocaleDateString('en-IN', {
        day: 'numeric',
        month: 'short',
        year: 'numeric',
      }),
      answers: {},
      goals: finalDraft.goals,
      sipInr: finalDraft.sipInr,
      lumpsumInr: finalDraft.lumpsumInr,
    });
  };

  const handleQuizComplete = async (finalDraft: typeof suitabilityDraft) => {
    await persistSuitabilityResult(finalDraft);
    setOnboardingStage('crafting');
  };

  const handleRetakeComplete = async (finalDraft: typeof suitabilityDraft) => {
    await persistSuitabilityResult(finalDraft);
    setRiskModalOpen(false);
  };

  if (onboardingStage === 'welcome') {
    return (
      <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="dark" />
        <WelcomeScreen
          onStartQuiz={() => setOnboardingStage('quiz')}
          onOpenCas={() => setCasModalOpen(true)}
          onSignIn={async () => {
            await completeOnboardingFlow();
            setActiveTab('account');
          }}
        />
        <CasUploadModal />
        {splashOverlay}
      </SafeAreaView>
    );
  }

  if (onboardingStage === 'quiz') {
    return (
      <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="dark" />
        <SuitabilityQuizScreen
          draft={suitabilityDraft}
          onChangeDraft={updateSuitabilityDraft}
          onBackToWelcome={() => setOnboardingStage('welcome')}
          onComplete={(finalDraft) => void handleQuizComplete(finalDraft)}
        />
      </SafeAreaView>
    );
  }

  if (onboardingStage === 'crafting') {
    return (
      <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="dark" />
        <CraftingBasketScreen onDone={() => setOnboardingStage('reveal')} />
      </SafeAreaView>
    );
  }

  if (onboardingStage === 'reveal') {
    return (
      <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="dark" />
        <BasketRevealScreen
          draft={suitabilityDraft}
          onContinue={() => setOnboardingStage('auth')}
          onRetake={() => setOnboardingStage('quiz')}
        />
      </SafeAreaView>
    );
  }

  if (onboardingStage === 'auth') {
    return (
      <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="dark" />
        <SaveBasketAuthScreen
          draft={suitabilityDraft}
          onBack={() => setOnboardingStage('reveal')}
          onSuccess={async (nextSession) => {
            await setSession(nextSession);
            setOnboardingStage('notifications');
          }}
        />
      </SafeAreaView>
    );
  }

  if (onboardingStage === 'notifications') {
    return (
      <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
        <StatusBar style="dark" />
        <NotificationPromptScreen
          basketName={assignedBasket.name}
          userEmail={session?.email}
          onDone={() => void completeOnboardingFlow()}
        />
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.root} edges={['top', 'left', 'right']}>
      <StatusBar style="dark" />
      <View style={styles.body}>
        <FadeInView key={activeTab} duration={190} offsetY={6} style={styles.body}>
          {activeTab === 'home' && <HomeScreen />}
          {activeTab === 'baskets' && <BasketsScreen />}
          {activeTab === 'portfolio' && <PortfolioScreen />}
          {activeTab === 'account' && <AccountScreen />}
        </FadeInView>
      </View>
      <BottomTabBar />
      <CasUploadModal />
      <Modal
        visible={riskModalOpen}
        animationType="slide"
        onRequestClose={() => setRiskModalOpen(false)}
      >
        <SafeAreaView style={styles.root} edges={['top', 'bottom', 'left', 'right']}>
          <SuitabilityQuizScreen
            draft={suitabilityDraft}
            onChangeDraft={updateSuitabilityDraft}
            onBackToWelcome={() => setRiskModalOpen(false)}
            onComplete={(finalDraft) => void handleRetakeComplete(finalDraft)}
          />
        </SafeAreaView>
      </Modal>
      <BasketRequestSheet />
      {splashOverlay}
    </SafeAreaView>
  );
};

export default function App() {
  const [fontsLoaded, fontError] = useFonts({
    Switzer_400Regular: require('./assets/fonts/Switzer-Regular.otf'),
    Switzer_500Medium: require('./assets/fonts/Switzer-Medium.otf'),
    Switzer_600SemiBold: require('./assets/fonts/Switzer-Semibold.otf'),
    Switzer_700Bold: require('./assets/fonts/Switzer-Bold.otf'),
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
    <SafeAreaProvider>
      <MfdProvider>
        <AppShell />
      </MfdProvider>
    </SafeAreaProvider>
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
