import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  DEFAULT_RISK_PROFILE,
  DPDP_POLICY_VERSION,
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
  clearConsentRecords,
  clearPendingOrder,
  clearSuitabilityDraft,
  DEFAULT_CHECKLIST,
  DEFAULT_SUITABILITY_DRAFT,
  loadChecklistState,
  loadConsentRecords,
  loadOnboardingComplete,
  loadPendingOrder,
  loadSuitabilityDraft,
  saveChecklistState,
  saveConsentRecords,
  saveOnboardingComplete,
  savePendingOrder,
  saveSuitabilityDraft,
} from '../services/onboardingStore';
import {
  deleteAccountRemote,
  fetchMfdProfile,
  postConsentAudit,
  requestMfdAccountDeletion,
  saveMfdProfile,
} from '../services/mfdApi';
import type {
  ActivationChecklistState,
  AuthSession,
  BasketId,
  ConsentRecord,
  ConsentType,
  MfdBasketSpec,
  OnboardingStage,
  PendingOrderRecord,
  PortfolioSnapshot,
  RequestSheetPrefill,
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
  signOut: () => Promise<void>;
  deleteAccount: () => Promise<void>;
  portfolio: PortfolioSnapshot | null;
  setPortfolio: (snap: PortfolioSnapshot | null) => void;
  pendingOrder: PendingOrderRecord | null;
  setPendingOrder: (order: PendingOrderRecord | null) => Promise<void>;
  replayOnboarding: () => Promise<void>;
  riskProfile: RiskProfileRecord;
  assignedBasket: MfdBasketSpec;
  saveRiskProfile: (record: RiskProfileRecord) => Promise<void>;
  riskModalOpen: boolean;
  setRiskModalOpen: (open: boolean) => void;
  casModalOpen: boolean;
  setCasModalOpen: (open: boolean) => void;
  requestSheetBasket: MfdBasketSpec | null;
  requestSheetPrefill: RequestSheetPrefill | null;
  openRequestSheet: (
    basket: MfdBasketSpec,
    prefill?: RequestSheetPrefill
  ) => void;
  closeRequestSheet: () => void;
  consentRecords: ConsentRecord[];
  recordConsent: (type: ConsentType, granted: boolean) => void;
  withdrawConsent: (type: ConsentType) => void;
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
  const [pendingOrder, setPendingOrderState] = useState<PendingOrderRecord | null>(null);
  const [riskProfile, setRiskProfile] = useState<RiskProfileRecord>(DEFAULT_RISK_PROFILE);
  const [riskModalOpen, setRiskModalOpen] = useState(false);
  const [casModalOpen, setCasModalOpen] = useState(false);
  const [requestSheetBasket, setRequestSheetBasket] = useState<MfdBasketSpec | null>(null);
  const [requestSheetPrefill, setRequestSheetPrefill] =
    useState<RequestSheetPrefill | null>(null);
  const [consentRecords, setConsentRecords] = useState<ConsentRecord[]>([]);

  useEffect(() => {
    (async () => {
      try {
        const [
          storedSession,
          storedRisk,
          storedDraft,
          storedDone,
          storedChecklist,
          storedOrder,
          storedConsents,
        ] = await Promise.all([
          loadStoredSession(),
          loadStoredRiskProfile(),
          loadSuitabilityDraft(),
          loadOnboardingComplete(),
          loadChecklistState(),
          loadPendingOrder(),
          loadConsentRecords(),
        ]);
        if (storedSession) {
          setSessionState(storedSession);
        }
        if (storedRisk) setRiskProfile(storedRisk);
        if (storedOrder) setPendingOrderState(storedOrder);
        setConsentRecords(storedConsents);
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
      if (next.email) {
        void fetchMfdProfile(next.email).then((res) => {
          if (!res?.found || !res.profile) return;
          const p = res.profile;
          setRiskProfile((prev) => {
            const hydrated: RiskProfileRecord = {
              ...prev,
              basketId: p.basket_id || prev.basketId,
              score:
                typeof p.risk_score === 'number' ? p.risk_score : prev.score,
              horizonLabel: p.horizon_label || prev.horizonLabel,
              sipInr: p.sip_inr ?? prev.sipInr,
              lumpsumInr: p.lumpsum_inr ?? prev.lumpsumInr,
              goals:
                Array.isArray(p.goals) && p.goals.length > 0
                  ? p.goals
                  : prev.goals,
              completedAt:
                prev.completedAt === 'Not completed yet' && p.updated_at
                  ? 'Synced from account'
                  : prev.completedAt,
            };
            void saveStoredRiskProfile(hydrated);
            return hydrated;
          });
        });
      }
    } else {
      await clearStoredSession();
      setPortfolioRaw(null);
    }
  }, []);

  const signOut = useCallback(async () => {
    await clearStoredSession();
    setSessionState(null);
    setPortfolioRaw(null);
  }, []);

  const setPendingOrder = useCallback(async (order: PendingOrderRecord | null) => {
    setPendingOrderState(order);
    if (order) {
      await savePendingOrder(order);
    } else {
      await clearPendingOrder();
    }
  }, []);

  const replayOnboarding = useCallback(async () => {
    await saveOnboardingComplete(false);
    setOnboardingStage('welcome');
  }, []);

  const deleteAccount = useCallback(async () => {
    if (session?.email) {
      await requestMfdAccountDeletion({
        email: session.email,
        reason: 'User requested account deletion from mobile app',
      });
    }
    if (session && session.isCognitoAuthed) {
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
    await clearPendingOrder();
    await clearConsentRecords();
    await saveOnboardingComplete(false);
    await saveChecklistState(DEFAULT_CHECKLIST);
    setSessionState(null);
    setRiskProfile(DEFAULT_RISK_PROFILE);
    setSuitabilityDraft(DEFAULT_SUITABILITY_DRAFT);
    setChecklist(DEFAULT_CHECKLIST);
    setConsentRecords([]);
    setPendingOrderState(null);
    setPortfolioRaw(null);
    setActiveTabRaw('home');
    setOnboardingStage('welcome');
  }, [session]);

  const recordConsent = useCallback((type: ConsentType, granted: boolean) => {
    const entry: ConsentRecord = {
      type,
      granted,
      grantedAt: new Date().toISOString(),
      policyVersion: DPDP_POLICY_VERSION,
    };
    setConsentRecords((prev) => {
      const next = [entry, ...prev.filter((r) => r.type !== type)];
      void saveConsentRecords(next);
      return next;
    });
  }, []);

  const withdrawConsent = useCallback(
    (type: ConsentType) => {
      recordConsent(type, false);
      if (session?.email) {
        void postConsentAudit({
          email: session.email,
          name: session.name,
          consent_type: type,
          policy_version: DPDP_POLICY_VERSION,
          granted: false,
        });
      }
    },
    [recordConsent, session]
  );

  const saveRiskProfile = useCallback(
    async (record: RiskProfileRecord) => {
      setRiskProfile(record);
      await saveStoredRiskProfile(record);
      updateChecklist({ suitabilityDone: true });
      if (session?.email) {
        void saveMfdProfile({
          email: session.email,
          name: session.name,
          phone: session.phone,
          basket_id: record.basketId,
          risk_score: record.score,
          horizon_label: record.horizonLabel,
          sip_inr: record.sipInr,
          lumpsum_inr: record.lumpsumInr,
          goals: record.goals,
        });
      }
    },
    [updateChecklist, session]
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
        signOut,
        deleteAccount,
        portfolio,
        setPortfolio,
        pendingOrder,
        setPendingOrder,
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
        consentRecords,
        recordConsent,
        withdrawConsent,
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
