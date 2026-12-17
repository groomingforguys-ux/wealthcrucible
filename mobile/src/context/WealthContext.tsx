import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  clearStoredSession,
  loadStoredSession,
  saveSession,
  signInWithCognito,
  signUpWithCognito,
  type AuthSession,
} from '../services/authStore';
import {
  fetchMeSummary,
  fetchThreeBaskets,
  setSessionToken,
  setUnauthorizedHandler,
} from '../services/wealthApi';
import type {
  AppTab,
  ExternalHoldingLot,
  MeSummaryResponse,
  ThreeBasketSummary,
} from '../types';

interface WealthContextValue {
  activeTab: AppTab;
  setActiveTab: (tab: AppTab) => void;

  // Live 3-Basket Catalog
  baskets: ThreeBasketSummary[];
  basketsLoading: boolean;
  basketsError: string | null;
  reloadBaskets: () => Promise<void>;

  // Authenticated Client Summary
  session: AuthSession | null;
  summary: MeSummaryResponse | null;
  summaryLoading: boolean;
  summaryError: string | null;
  reloadSummary: () => Promise<void>;

  // Auth actions
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string) => Promise<void>;
  signInWithToken: (token: string, email?: string) => Promise<void>;
  signOut: () => Promise<void>;

  // Shared X-Ray / Personalization lots (from CAS upload or CSV)
  uploadedLots: ExternalHoldingLot[];
  setUploadedLots: (lots: ExternalHoldingLot[]) => void;

  // Modal sheets
  selectedBasketSlug: string | null;
  openBasketDetailSheet: (slug: string) => void;
  closeBasketDetailSheet: () => void;
  accountSheetOpen: boolean;
  openAccountSheet: () => void;
  closeAccountSheet: () => void;
  isDriftActionable: boolean;
  isPrivacyMode: boolean;
}

const WealthContext = createContext<WealthContextValue | null>(null);

export const WealthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activeTab, setActiveTab] = useState<AppTab>('home');

  const [baskets, setBaskets] = useState<ThreeBasketSummary[]>([]);
  const [basketsLoading, setBasketsLoading] = useState<boolean>(true);
  const [basketsError, setBasketsError] = useState<string | null>(null);

  const [session, setSession] = useState<AuthSession | null>(null);
  const [summary, setSummary] = useState<MeSummaryResponse | null>(null);
  const [summaryLoading, setSummaryLoading] = useState<boolean>(false);
  const [summaryError, setSummaryError] = useState<string | null>(null);

  const [uploadedLots, setUploadedLots] = useState<ExternalHoldingLot[]>([]);
  const [selectedBasketSlug, setSelectedBasketSlug] = useState<string | null>(null);
  const [accountSheetOpen, setAccountSheetOpen] = useState<boolean>(false);

  const reloadBaskets = useCallback(async () => {
    setBasketsLoading(true);
    setBasketsError(null);
    try {
      const items = await fetchThreeBaskets();
      setBaskets(items);
    } catch (err: unknown) {
      setBasketsError(err instanceof Error ? err.message : 'Unable to load 3-Basket Engine');
    } finally {
      setBasketsLoading(false);
    }
  }, []);

  const reloadSummary = useCallback(async () => {
    setSummaryLoading(true);
    setSummaryError(null);
    try {
      const data = await fetchMeSummary();
      setSummary(data);
    } catch (err: unknown) {
      setSummaryError(err instanceof Error ? err.message : 'Unable to load portfolio summary');
    } finally {
      setSummaryLoading(false);
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setSession(null);
      setSessionToken(null);
      setSummary(null);
    });
    void reloadBaskets();
    loadStoredSession().then((stored) => {
      if (stored) {
        setSession(stored);
        setSessionToken(stored.accessToken);
        void reloadSummary();
      }
    });
  }, [reloadBaskets, reloadSummary]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      const s = await signInWithCognito(email, password);
      setSession(s);
      setSessionToken(s.accessToken);
      await reloadSummary();
    },
    [reloadSummary]
  );

  const signUp = useCallback(
    async (email: string, password: string) => {
      const s = await signUpWithCognito(email, password);
      setSession(s);
      setSessionToken(s.accessToken);
      await reloadSummary();
    },
    [reloadSummary]
  );

  const signInWithToken = useCallback(
    async (token: string, email = 'client@sikkawealth.com') => {
      const s: AuthSession = { accessToken: token.trim(), email };
      await saveSession(s);
      setSession(s);
      setSessionToken(s.accessToken);
      await reloadSummary();
    },
    [reloadSummary]
  );

  const signOut = useCallback(async () => {
    await clearStoredSession();
    setSession(null);
    setSessionToken(null);
    setSummary(null);
  }, []);

  return (
    <WealthContext.Provider
      value={{
        activeTab,
        setActiveTab,
        baskets,
        basketsLoading,
        basketsError,
        reloadBaskets,
        session,
        summary,
        summaryLoading,
        summaryError,
        reloadSummary,
        signIn,
        signUp,
        signInWithToken,
        signOut,
        uploadedLots,
        setUploadedLots,
        selectedBasketSlug,
        openBasketDetailSheet: (slug) => setSelectedBasketSlug(slug),
        closeBasketDetailSheet: () => setSelectedBasketSlug(null),
        accountSheetOpen,
        openAccountSheet: () => setAccountSheetOpen(true),
        closeAccountSheet: () => setAccountSheetOpen(false),
        isDriftActionable: (summary?.target_allocation?.tracking_error_bps ?? 0) >= 500,
        isPrivacyMode: false,
      }}
    >
      {children}
    </WealthContext.Provider>
  );
};

export function useWealth(): WealthContextValue {
  const ctx = useContext(WealthContext);
  if (!ctx) {
    throw new Error('useWealth must be used inside WealthProvider');
  }
  return ctx;
}
