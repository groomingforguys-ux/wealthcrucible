import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  DEFAULT_RISK_PROFILE,
  DEMO_PORTFOLIO,
  MFD_BASKETS,
} from '../lib/mfdConfig';
import {
  clearStoredRiskProfile,
  clearStoredSession,
  deleteCognitoUser,
  loadStoredRiskProfile,
  loadStoredSession,
  saveSession,
  saveStoredRiskProfile,
} from '../services/authStore';
import {
  clearSuitabilityDraft,
  DEFAULT_CHECKLIST,
  DEFAULT_SUITABILITY_DRAFT,
  loadChecklistState,
  loadOnboardingComplete,
  loadSuitabilityDraft,
  saveChecklistState,
  saveOnboardingComplete,
  saveSuitabilityDraft,
} from '../services/onboardingStore';
import { deleteAccountRemote } from '../services/mfdApi';
import type {
  ActivationChecklistState,
  AuthSession,
  BasketId,
  MfdBasketSpec,
  OnboardingStage,
  PortfolioSnapshot,
  RiskProfileRecord,
  SuitabilityDraft,
} from '../types';

export type TabKey = 'home' | 'baskets' | 'portfolio' | 'account';

interface MfdContextValue {
  ready: boolean;
  onboardingStage: OnboardingStage;
  setOnboardingStage: (stage: OnboardingStage) => void;
  suitabilityDraft: SuitabilityDraft;
  updateSuitabilityDraft: (draft: SuitabilityDraft) => void;
  checklist: ActivationChecklistState;
  updateChecklist: (patch: Partial<ActivationChecklistState>) => void;
  completeOnboardingFlow: () => Promise<void>;
  activeTab: TabKey;
  setActiveTab: (tab: TabKey) => void;
  session: AuthSession | null;
  setSession: (session: AuthSession | null) => Promise<void>;
  enterGuestMode: () => Promise<void>;
  signOut: () => Promise<void>;
  deleteAccount: () => Promise<void>;
  portfolio: PortfolioSnapshot | null;
  setPortfolio: (snap: PortfolioSnapshot | null) => void;
  resetToDemoPortfolio: () => void;
  replayOnboarding: () => Promise<void>;
  riskProfile: RiskProfileRecord;
  assignedBasket: MfdBasketSpec;
  saveRiskProfile: (record: RiskProfileRecord) => Promise<void>;
  riskModalOpen: boolean;
  setRiskModalOpen: (open: boolean) => void;
  casModalOpen: boolean;
  setCasModalOpen: (open: boolean) => void;
  requestSheetBasket: MfdBasketSpec | null;
  requestSheetPrefill: { intent?: 'SIP' | 'Lumpsum' | 'Rebalance'; amountInr?: number; note?: string } | null;
  openRequestSheet: (
    basket: MfdBasketSpec,
    prefill?: { intent?: 'SIP' | 'Lumpsum' | 'Rebalance'; amountInr?: number; note?: string }
  ) => void;
  closeRequestSheet: () => void;
}

const MfdContext = createContext<MfdContextValue | null>(null);

export const MfdProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [ready, setReady] = useState(false);
  const [onboardingStage, setOnboardingStage] = useState<OnboardingStage>('welcome');
  const [suitabilityDraft, setSuitabilityDraft] = useState<SuitabilityDraft>(
    DEFAULT_SUITABILITY_DRAFT
  );
  const [checklist, setChecklist] = useState<ActivationChecklistState>(DEFAULT_CHECKLIST);
  const [activeTab, setActiveTabRaw] = useState<TabKey>('home');
  const [session, setSessionState] = useState<AuthSession | null>(null);
  const [portfolio, setPortfolioRaw] = useState<PortfolioSnapshot | null>(null);
  const [riskProfile, setRiskProfile] = useState<RiskProfileRecord>(DEFAULT_RISK_PROFILE);
  const [riskModalOpen, setRiskModalOpen] = useState(false);
  const [casModalOpen, setCasModalOpen] = useState(false);
  const [requestSheetBasket, setRequestSheetBasket] = useState<MfdBasketSpec | null>(null);
  const [requestSheetPrefill, setRequestSheetPrefill] = useState<{
    intent?: 'SIP' | 'Lumpsum' | 'Rebalance';
    amountInr?: number;
    note?: string;
  } | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [storedSession, storedRisk, storedDraft, storedDone, storedChecklist] =
          await Promise.all([
            loadStoredSession(),
            loadStoredRiskProfile(),
            loadSuitabilityDraft(),
            loadOnboardingComplete(),
            loadChecklistState(),
          ]);
        if (storedSession) {
          setSessionState(storedSession);
          if (storedSession.isGuest) {
            setPortfolioRaw(DEMO_PORTFOLIO);
          }
        }
        if (storedRisk) setRiskProfile(storedRisk);
        setSuitabilityDraft(storedDraft);
        setChecklist(storedChecklist);
        if (storedDone || storedSession) {
          setOnboardingStage('done');
        }
      } finally {
        setReady(true);
      }
    })();
  }, []);

  const updateSuitabilityDraft = useCallback((next: SuitabilityDraft) => {
    setSuitabilityDraft(next);
    void saveSuitabilityDraft(next);
  }, []);

  const updateChecklist = useCallback((patch: Partial<ActivationChecklistState>) => {
    setChecklist((prev) => {
      const next = { ...prev, ...patch };
      void saveChecklistState(next);
      return next;
    });
  }, []);

  const completeOnboardingFlow = useCallback(async () => {
    await saveOnboardingComplete(true);
    setOnboardingStage('done');
    setActiveTabRaw('home');
  }, []);

  const setActiveTab = useCallback(
    (tab: TabKey) => {
      setActiveTabRaw(tab);
      if (tab === 'baskets') {
        updateChecklist({ basketReviewed: true });
      }
    },
    [updateChecklist]
  );

  const setPortfolio = useCallback(
    (snap: PortfolioSnapshot | null) => {
      setPortfolioRaw(snap);
      if (snap?.source === 'cas') {
        updateChecklist({ casUploaded: true });
        if (onboardingStage === 'welcome') {
          setOnboardingStage('done');
          void saveOnboardingComplete(true);
        }
      }
    },
    [updateChecklist, onboardingStage]
  );

  const setSession = useCallback(async (next: AuthSession | null) => {
    setSessionState(next);
    if (next) {
      await saveSession(next);
      if (next.isGuest) {
        setPortfolioRaw(DEMO_PORTFOLIO);
      }
    } else {
      await clearStoredSession();
      setPortfolioRaw(null);
    }
  }, []);

  const enterGuestMode = useCallback(async () => {
    const guest: AuthSession = {
      accessToken: '',
      email: 'demo.reviewer@sikkawealth.com',
      isGuest: true,
    };
    await saveSession(guest);
    setSessionState(guest);
    setPortfolioRaw(DEMO_PORTFOLIO);
  }, []);

  const signOut = useCallback(async () => {
    await clearStoredSession();
    setSessionState(null);
    setPortfolioRaw(null);
  }, []);

  const replayOnboarding = useCallback(async () => {
    await saveOnboardingComplete(false);
    setOnboardingStage('welcome');
  }, []);

  const deleteAccount = useCallback(async () => {
    if (session && !session.isGuest && session.isCognitoAuthed) {
      if (session.accessToken) {
        try {
          await deleteAccountRemote(session.accessToken);
        } catch {
          // Proceed to delete Cognito user and clear local device data even if
          // backend profile cleanup is temporarily unreachable.
        }
      }
      if (session.cognitoAccessToken) {
        try {
          await deleteCognitoUser(session.cognitoAccessToken);
        } catch {
          // Non-blocking fallback so local session is still wiped cleanly.
        }
      }
    }
    await clearStoredSession();
    await clearStoredRiskProfile();
    await clearSuitabilityDraft();
    await saveOnboardingComplete(false);
    await saveChecklistState(DEFAULT_CHECKLIST);
    setSessionState(null);
    setRiskProfile(DEFAULT_RISK_PROFILE);
    setSuitabilityDraft(DEFAULT_SUITABILITY_DRAFT);
    setChecklist(DEFAULT_CHECKLIST);
    setPortfolioRaw(null);
    setActiveTabRaw('home');
    setOnboardingStage('welcome');
  }, [session]);

  const saveRiskProfile = useCallback(
    async (record: RiskProfileRecord) => {
      setRiskProfile(record);
      await saveStoredRiskProfile(record);
      updateChecklist({ suitabilityDone: true });
    },
    [updateChecklist]
  );

  const assignedBasket =
    MFD_BASKETS.find((b) => b.id === (riskProfile.basketId as BasketId)) || MFD_BASKETS[1];

  return (
    <MfdContext.Provider
      value={{
        ready,
        onboardingStage,
        setOnboardingStage,
        suitabilityDraft,
        updateSuitabilityDraft,
        checklist,
        updateChecklist,
        completeOnboardingFlow,
        activeTab,
        setActiveTab,
        session,
        setSession,
        enterGuestMode,
        signOut,
        deleteAccount,
        portfolio,
        setPortfolio,
        resetToDemoPortfolio: () => setPortfolioRaw(DEMO_PORTFOLIO),
        replayOnboarding,
        riskProfile,
        assignedBasket,
        saveRiskProfile,
        riskModalOpen,
        setRiskModalOpen,
        casModalOpen,
        setCasModalOpen,
        requestSheetBasket,
        requestSheetPrefill,
        openRequestSheet: (basket, prefill) => {
          setRequestSheetPrefill(prefill || null);
          setRequestSheetBasket(basket);
        },
        closeRequestSheet: () => {
          setRequestSheetBasket(null);
          setRequestSheetPrefill(null);
        },
      }}
    >
      {children}
    </MfdContext.Provider>
  );
};

export function useMfd(): MfdContextValue {
  const ctx = useContext(MfdContext);
  if (!ctx) throw new Error('useMfd must be used inside MfdProvider');
  return ctx;
}
