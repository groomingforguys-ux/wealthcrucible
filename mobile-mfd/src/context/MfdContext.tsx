import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  DEFAULT_RISK_PROFILE,
  DEMO_PORTFOLIO,
  MFD_BASKETS,
} from '../lib/mfdConfig';
import {
  clearStoredRiskProfile,
  clearStoredSession,
  loadStoredRiskProfile,
  loadStoredSession,
  saveSession,
  saveStoredRiskProfile,
} from '../services/authStore';
import { deleteAccountRemote } from '../services/mfdApi';
import type {
  AuthSession,
  BasketId,
  MfdBasketSpec,
  PortfolioSnapshot,
  RiskProfileRecord,
} from '../types';

export type TabKey = 'home' | 'baskets' | 'portfolio' | 'account';

interface MfdContextValue {
  ready: boolean;
  activeTab: TabKey;
  setActiveTab: (tab: TabKey) => void;
  session: AuthSession | null;
  setSession: (session: AuthSession | null) => Promise<void>;
  enterGuestMode: () => Promise<void>;
  signOut: () => Promise<void>;
  deleteAccount: () => Promise<void>;
  portfolio: PortfolioSnapshot;
  setPortfolio: (snap: PortfolioSnapshot) => void;
  resetToDemoPortfolio: () => void;
  riskProfile: RiskProfileRecord;
  assignedBasket: MfdBasketSpec;
  saveRiskProfile: (record: RiskProfileRecord) => Promise<void>;
  riskModalOpen: boolean;
  setRiskModalOpen: (open: boolean) => void;
  casModalOpen: boolean;
  setCasModalOpen: (open: boolean) => void;
  requestSheetBasket: MfdBasketSpec | null;
  openRequestSheet: (basket: MfdBasketSpec) => void;
  closeRequestSheet: () => void;
}

const MfdContext = createContext<MfdContextValue | null>(null);

export const MfdProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [ready, setReady] = useState(false);
  const [activeTab, setActiveTab] = useState<TabKey>('home');
  const [session, setSessionState] = useState<AuthSession | null>(null);
  const [portfolio, setPortfolio] = useState<PortfolioSnapshot>(DEMO_PORTFOLIO);
  const [riskProfile, setRiskProfile] = useState<RiskProfileRecord>(DEFAULT_RISK_PROFILE);
  const [riskModalOpen, setRiskModalOpen] = useState(false);
  const [casModalOpen, setCasModalOpen] = useState(false);
  const [requestSheetBasket, setRequestSheetBasket] = useState<MfdBasketSpec | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [storedSession, storedRisk] = await Promise.all([
          loadStoredSession(),
          loadStoredRiskProfile(),
        ]);
        if (storedSession) setSessionState(storedSession);
        if (storedRisk) setRiskProfile(storedRisk);
      } finally {
        setReady(true);
      }
    })();
  }, []);

  const setSession = useCallback(async (next: AuthSession | null) => {
    setSessionState(next);
    if (next) {
      await saveSession(next);
    } else {
      await clearStoredSession();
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
    setPortfolio(DEMO_PORTFOLIO);
  }, []);

  const signOut = useCallback(async () => {
    await clearStoredSession();
    setSessionState(null);
  }, []);

  const deleteAccount = useCallback(async () => {
    if (session && !session.isGuest && session.accessToken) {
      await deleteAccountRemote(session.accessToken);
    }
    await clearStoredSession();
    await clearStoredRiskProfile();
    setSessionState(null);
    setRiskProfile(DEFAULT_RISK_PROFILE);
    setPortfolio(DEMO_PORTFOLIO);
  }, [session]);

  const saveRiskProfile = useCallback(async (record: RiskProfileRecord) => {
    setRiskProfile(record);
    await saveStoredRiskProfile(record);
  }, []);

  const assignedBasket =
    MFD_BASKETS.find((b) => b.id === (riskProfile.basketId as BasketId)) || MFD_BASKETS[1];

  return (
    <MfdContext.Provider
      value={{
        ready,
        activeTab,
        setActiveTab,
        session,
        setSession,
        enterGuestMode,
        signOut,
        deleteAccount,
        portfolio,
        setPortfolio,
        resetToDemoPortfolio: () => setPortfolio(DEMO_PORTFOLIO),
        riskProfile,
        assignedBasket,
        saveRiskProfile,
        riskModalOpen,
        setRiskModalOpen,
        casModalOpen,
        setCasModalOpen,
        requestSheetBasket,
        openRequestSheet: (basket) => setRequestSheetBasket(basket),
        closeRequestSheet: () => setRequestSheetBasket(null),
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
