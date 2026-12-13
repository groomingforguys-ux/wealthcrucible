import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  computeSikkaRebalance,
  executeLiveRebalance,
  fetchClientSession,
  fetchGoalRebalance,
  fetchLiveModelPortfolio,
  INITIAL_ACTIVITY,
  INITIAL_HOLDINGS,
  INITIAL_REBALANCE_PROPOSAL,
  INITIAL_TAX_LOTS,
  previewCustomAiPortfolio,
} from '../services/wealthApi';
import {
  ActivityEvent,
  BatchOrderRecord,
  BrokerId,
  BuildMode,
  KycProgressState,
  NotificationPrefs,
  OutsideAssetRow,
  PersonalizedMandate,
  PortfolioHolding,
  PortfolioSubTab,
  RebalanceProposal,
  RiskProfileResult,
  SipPlanRecord,
  TabType,
  TaxHarvestLot,
} from '../types';

interface WealthContextValue {
  // Navigation & Sheets
  activeTab: TabType;
  setActiveTab: (tab: TabType) => void;
  portfolioSubTab: PortfolioSubTab;
  setPortfolioSubTab: (sub: PortfolioSubTab) => void;
  rebalanceSheetOpen: boolean;
  openRebalanceSheet: () => void;
  closeRebalanceSheet: () => void;
  investSheetOpen: boolean;
  openInvestSheet: () => void;
  closeInvestSheet: () => void;
  selectedHoldingTicker: string | null;
  openStockDetailSheet: (ticker: string) => void;
  closeStockDetailSheet: () => void;
  stressTestSheetOpen: boolean;
  openStressTestSheet: () => void;
  closeStressTestSheet: () => void;
  accountSheetOpen: boolean;
  openAccountSheet: () => void;
  closeAccountSheet: () => void;
  onboardingOpen: boolean;
  openOnboarding: () => void;
  closeOnboarding: () => void;
  selectedBasketId: 'SHIELD' | 'CORE' | 'EDGE' | null;
  openBasketDetailSheet: (id: 'SHIELD' | 'CORE' | 'EDGE') => void;
  closeBasketDetailSheet: () => void;
  healthCheckSheetOpen: boolean;
  openHealthCheckSheet: () => void;
  closeHealthCheckSheet: () => void;
  riskProfileOpen: boolean;
  openRiskProfile: () => void;
  closeRiskProfile: () => void;
  calculatorsOpen: boolean;
  openCalculators: () => void;
  closeCalculators: () => void;
  profileOpen: boolean;
  openProfile: () => void;
  closeProfile: () => void;
  notificationsOpen: boolean;
  openNotifications: () => void;
  closeNotifications: () => void;
  importCasOpen: boolean;
  openImportCas: () => void;
  closeImportCas: () => void;
  fundsSipOpen: boolean;
  openFundsSip: () => void;
  closeFundsSip: () => void;
  investorEducationOpen: boolean;
  openInvestorEducation: () => void;
  closeInvestorEducation: () => void;
  batchOrders: BatchOrderRecord[];

  // v3 KYC, Risk Profile, Outside Assets, SIPs & Notifications
  kycState: KycProgressState;
  updateKycState: (patch: Partial<KycProgressState>) => void;
  riskProfile: RiskProfileResult;
  previousRiskProfile: RiskProfileResult | null;
  saveRiskProfile: (next: RiskProfileResult) => void;
  outsideAssets: OutsideAssetRow[];
  outsideNetWorthINR: number;
  importCasHoldings: (pan: string, dob: string) => void;
  sipPlans: SipPlanRecord[];
  toggleSipStatus: (id: string) => void;
  fixFailedSip: (id: string) => void;
  addSipPlan: (basketId: 'SHIELD' | 'CORE' | 'EDGE', sipType: 'Regular' | 'Step-Up' | 'Flexible', amountINR: number) => void;
  notificationPrefs: NotificationPrefs;
  updateNotificationPrefs: (patch: Partial<NotificationPrefs>) => void;
  lastSyncedLabel: string;

  // Portfolio & Strategy State
  isPrivacyMode: boolean;
  setIsPrivacyMode: (v: boolean) => void;
  togglePrivacyMode: () => void;
  requireFaceId: boolean;
  setRequireFaceId: (v: boolean) => void;
  hideOnLaunch: boolean;
  setHideOnLaunch: (v: boolean) => void;

  activeStrategy: string;
  setActiveStrategy: (name: string) => void;
  buildMode: BuildMode;
  setBuildMode: (mode: BuildMode) => void;
  activeBroker: BrokerId;
  setActiveBroker: (broker: BrokerId) => void;

  netWorthINR: number;
  totalGainINR: number;
  xirrPct: number;
  driftPct: number;
  driftBandPct: number;
  isDriftActionable: boolean;

  holdings: PortfolioHolding[];
  toggleHoldingLockout: (ticker: string) => void;
  activity: ActivityEvent[];
  rebalanceProposal: RebalanceProposal;
  executeRebalance: () => Promise<{ ok: boolean; message?: string }>;
  deployCash: (amountINR: number, mode: 'One-Time' | 'Monthly SIP') => void;
  clientId: string | null;
  subscriptionActive: boolean;
  activeBlueprintId: string | null;

  // Tax Harvesting
  taxLots: TaxHarvestLot[];
  ltcgUsedINR: number;
  ltcgAnnualLimitINR: number;
  harvestTaxLot: (lotId: string) => void;

  // Personalized Mandate
  mandate: PersonalizedMandate;
  updateMandate: (patch: Partial<PersonalizedMandate>) => void;

  // Live Refresh & Computed Day Gain
  dayGainINR: number;
  dayGainPct: number;
  dataSource: 'live' | 'cached';
  isRefreshing: boolean;
  refreshPortfolio: () => Promise<void>;
}

const DEFAULT_MANDATE: PersonalizedMandate = {
  corpusINR: 2500000,
  horizon: '5–10 Yrs',
  drawdownComfort: 'Balanced',
  driftBandPct: 3.5,
  taxSlab: '30%',
  excludedTickers: ['INFY', 'TCS'],
  equityPct: 60,
  goldPct: 25,
  debtPct: 15,
  stockCount: 14,
  estimatedDriftBandPct: 3.5,
};

const WealthContext = createContext<WealthContextValue | null>(null);

export const WealthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activeTab, setActiveTab] = useState<TabType>('home');
  const [portfolioSubTab, setPortfolioSubTab] = useState<PortfolioSubTab>('holdings');

  const [rebalanceSheetOpen, setRebalanceSheetOpen] = useState(false);
  const [investSheetOpen, setInvestSheetOpen] = useState(false);
  const [selectedHoldingTicker, setSelectedHoldingTicker] = useState<string | null>(null);
  const [stressTestSheetOpen, setStressTestSheetOpen] = useState(false);
  const [accountSheetOpen, setAccountSheetOpen] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(false);
  const [selectedBasketId, setSelectedBasketId] = useState<'SHIELD' | 'CORE' | 'EDGE' | null>(null);
  const [healthCheckSheetOpen, setHealthCheckSheetOpen] = useState(false);
  const [riskProfileOpen, setRiskProfileOpen] = useState(false);
  const [calculatorsOpen, setCalculatorsOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [importCasOpen, setImportCasOpen] = useState(false);
  const [fundsSipOpen, setFundsSipOpen] = useState(false);
  const [investorEducationOpen, setInvestorEducationOpen] = useState(false);

  const [kycState, setKycState] = useState<KycProgressState>({
    phone: '',
    step: 1,
    panCompleted: true,
    ekycCompleted: false,
    bankCompleted: false,
    nomineeCompleted: false,
    advisorySigned: false,
    riskDisclosureSigned: false,
    autopaySigned: false,
    dematRoute: 'sikka_direct',
  });

  const [riskProfile, setRiskProfile] = useState<RiskProfileResult>({
    tier: 'Balanced',
    score: 64,
    recommendedBasket: 'CORE',
    rationale: 'Your 5–10 year horizon and moderate drawdown comfort fit quality equity compounders cushioned by sovereign gold and short debt.',
    healthVerdict: '88% healthy · 2 tax-lot actions ready this quarter',
    answers: [3, 3, 4, 3, 3, 3, 4],
  });
  const [previousRiskProfile, setPreviousRiskProfile] = useState<RiskProfileResult | null>(null);

  const [outsideAssets, setOutsideAssets] = useState<OutsideAssetRow[]>([
    {
      id: 'out-mf-1',
      assetClass: 'Mutual Funds',
      label: 'Parag Parikh Flexi Cap + 2 Funds',
      source: 'CAS PDF',
      syncedLabel: 'Synced 14d ago',
      valueINR: 485000,
      countLabel: '3 funds',
    },
    {
      id: 'out-fd-1',
      assetClass: 'Fixed Deposits',
      label: 'HDFC Sweep & Tax-Saver FD',
      source: 'SMS Trail',
      syncedLabel: 'Synced 4d ago',
      valueINR: 220000,
      countLabel: '2 deposits',
    },
    {
      id: 'out-nps-1',
      assetClass: 'NPS',
      label: 'Tier-I NPS Corporate',
      source: 'CAS PDF',
      syncedLabel: 'Synced 14d ago',
      valueINR: 310000,
      countLabel: '1 PRAN',
    },
  ]);

  const [sipPlans, setSipPlans] = useState<SipPlanRecord[]>([
    {
      id: 'SIP-CORE-01',
      basketId: 'CORE',
      sipType: 'Step-Up',
      amountINR: 25000,
      nextDate: '10 Dec 2026',
      status: 'Active',
    },
    {
      id: 'SIP-SHIELD-02',
      basketId: 'SHIELD',
      sipType: 'Regular',
      amountINR: 15000,
      nextDate: '05 Dec 2026 (Retry 08 Dec)',
      status: 'Failed',
      failedReason: 'Bank mandate limit exceeded · 1-tap fix available',
    },
  ]);

  const [notificationPrefs, setNotificationPrefs] = useState<NotificationPrefs>({
    tradeDone: true,
    sipAlert: true,
    rebalanceReady: true,
    taxDeadline: true,
    quietHours: false,
  });

  const [lastSyncedLabel, setLastSyncedLabel] = useState<string>('Preview data · Updated today');
  const [batchOrders, setBatchOrders] = useState<BatchOrderRecord[]>([
    {
      id: 'ORD-2026-1128',
      title: 'Auto-Rebalance · Sikka CORE',
      broker: 'Direct Demat',
      dateLabel: '28 Nov 2026',
      legsCount: 6,
      filledCount: 6,
      totalValueINR: 84200,
      status: 'Filled',
      steps: [
        { label: 'Order Prepared', done: true },
        { label: '2FA Approved', done: true },
        { label: 'In Your Demat', done: true },
      ],
    },
    {
      id: 'ORD-2026-1105',
      title: 'Monthly SIP · Underweight Route',
      broker: 'Direct Demat',
      dateLabel: '05 Nov 2026',
      legsCount: 4,
      filledCount: 4,
      totalValueINR: 50000,
      status: 'Filled',
      steps: [
        { label: 'Order Prepared', done: true },
        { label: '2FA Approved', done: true },
        { label: 'In Your Demat', done: true },
      ],
    },
  ]);

  const [isPrivacyMode, setIsPrivacyMode] = useState(false);
  const [requireFaceId, setRequireFaceId] = useState(true);
  const [hideOnLaunch, setHideOnLaunch] = useState(false);

  const [activeStrategy, setActiveStrategy] = useState('Sikka CORE');
  const [buildMode, setBuildMode] = useState<BuildMode>('curated');
  const [activeBroker, setActiveBroker] = useState<BrokerId>('Direct Demat');

  const [netWorthINR, setNetWorthINR] = useState(1542800);
  const [totalGainINR] = useState(242800);
  const [xirrPct] = useState(18.6);
  const [driftPct, setDriftPct] = useState(3.8);

  const [holdings, setHoldings] = useState<PortfolioHolding[]>(INITIAL_HOLDINGS);
  const [activity, setActivity] = useState<ActivityEvent[]>(INITIAL_ACTIVITY);
  const [taxLots, setTaxLots] = useState<TaxHarvestLot[]>(INITIAL_TAX_LOTS);
  const [ltcgUsedINR, setLtcgUsedINR] = useState(82600);
  const ltcgAnnualLimitINR = 125000;

  const [mandate, setMandate] = useState<PersonalizedMandate>(DEFAULT_MANDATE);
  const [clientId, setClientId] = useState<string | null>(null);
  const [subscriptionActive, setSubscriptionActive] = useState(false);
  const [activeBlueprintId, setActiveBlueprintId] = useState<string | null>(null);
  const [liveRebalanceProposal, setLiveRebalanceProposal] = useState<RebalanceProposal | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [dataSource, setDataSource] = useState<'live' | 'cached'>('cached');

  const hydrateFromBackend = useCallback(async () => {
    const me = await fetchClientSession();
    if (!me) return false;
    setClientId(me.client_id);
    setSubscriptionActive(me.subscription?.status === 'ACTIVE');
    setActiveBlueprintId(me.latest_blueprint?.blueprint_id || me.subscription?.active_blueprint_id || null);
    setLtcgUsedINR(me.ltcg_exemption_used_inr || 0);
    if (me.portfolio_value_inr > 0) {
      setNetWorthINR(me.portfolio_value_inr);
    }
    if (me.holdings && me.holdings.length > 0) {
      const tot = me.portfolio_value_inr || me.holdings.reduce((s, h) => s + h.market_value_inr, 0) || 1;
      setHoldings(
        me.holdings.map((h) => ({
          ticker: h.ticker,
          name: h.ticker,
          sleeve: 'Quality Equity',
          shares: h.shares,
          avgBuyPrice: h.avg_buy_price,
          currentPrice: h.current_price,
          targetWeightPct: Number(((h.market_value_inr / tot) * 100).toFixed(1)),
          actualWeightPct: Number(((h.market_value_inr / tot) * 100).toFixed(1)),
          ltcgPct: 50,
          stcgPct: 50,
          lockedOut: false,
          depository: 'Direct Demat',
        }))
      );
      setDataSource('live');
      setLastSyncedLabel('Live CDSL/NSDL · synced');
    } else {
      setHoldings([]);
      setNetWorthINR(me.portfolio_value_inr || 0);
      setTaxLots([]);
      setDataSource('live');
      setLastSyncedLabel('Connect Broker or Upload CAS');
    }
    return true;
  }, []);

  useEffect(() => {
    void hydrateFromBackend();
  }, [hydrateFromBackend]);

  const dayGainINR = useMemo(() => {
    const total = holdings.reduce((acc, h) => acc + h.shares * h.currentPrice, 0);
    return Math.round(total * 0.0074);
  }, [holdings]);

  const dayGainPct = 0.74;

  const refreshPortfolio = useCallback(async () => {
    setIsRefreshing(true);
    try {
      await hydrateFromBackend();
      const holdingsMap = Object.fromEntries(
        holdings.map((h) => [h.ticker, h.shares])
      );
      const horizonYrs = mandate.horizon === '3–5 Yrs' ? 4 : mandate.horizon === '5–10 Yrs' ? 7 : 12;
      if (clientId) {
        const goalReb = await fetchGoalRebalance({
          clientId,
          holdings: holdingsMap,
          goal: 'TAX_AWARE',
          horizonYears: horizonYrs,
          broker: activeBroker,
        });
        setLiveRebalanceProposal(goalReb);
        setDataSource('live');
      } else {
        const targetWeights: Record<string, number> = {};
        const totalTarget = holdings.reduce((s, h) => s + h.targetWeightPct, 0) || 100;
        holdings.forEach((h) => {
          targetWeights[h.ticker] = Number((h.targetWeightPct / totalTarget).toFixed(4));
        });
        const [liveHoldings, sikkaReb] = await Promise.all([
          fetchLiveModelPortfolio(),
          holdings.length > 0
            ? computeSikkaRebalance({
                target_weights: targetWeights,
                current_holdings: holdings.map((h) => ({
                  symbol: h.ticker,
                  units: h.shares,
                  avg_cost: h.avgBuyPrice,
                  current_price: h.currentPrice,
                })),
                drift_band_pct: mandate.driftBandPct,
                incoming_sip: 0,
              })
            : Promise.resolve(null),
        ]);
        if (sikkaReb && sikkaReb.orders.length > 0) {
          setLiveRebalanceProposal({
            ...INITIAL_REBALANCE_PROPOSAL,
            broker: activeBroker,
            needsRebalance: sikkaReb.needs_rebalance,
            estimatedTurnoverPct: sikkaReb.estimated_turnover_pct,
            estimatedCostBps: sikkaReb.estimated_cost_bps,
            productKind: 'mutual_funds',
            trades: sikkaReb.orders.map((o) => {
              const matched = holdings.find((h) => h.ticker === o.symbol);
              return {
                side: o.action,
                ticker: o.symbol,
                name: matched?.name || o.symbol,
                shares: Math.max(1, Math.round(o.units)),
                priceINR: matched?.currentPrice || (o.units > 0 ? Math.round(o.amount_inr / o.units) : 0),
                valueINR: Math.round(o.amount_inr),
                reason:
                  o.action === 'SELL'
                    ? `Trimmed from ${o.current_weight_pct.toFixed(1)}% to ${o.target_weight_pct.toFixed(1)}%`
                    : `Restored from ${o.current_weight_pct.toFixed(1)}% to ${o.target_weight_pct.toFixed(1)}%`,
              };
            }),
          });
        }
        if (liveHoldings && liveHoldings.length > 0) {
          setDataSource('live');
        }
      }
    } catch {
      setDataSource('cached');
    } finally {
      setIsRefreshing(false);
    }
  }, [hydrateFromBackend, holdings, mandate.horizon, mandate.driftBandPct, activeBroker, clientId]);

  const togglePrivacyMode = useCallback(() => {
    setIsPrivacyMode((prev) => !prev);
  }, []);

  const toggleHoldingLockout = useCallback((ticker: string) => {
    setHoldings((prev) =>
      prev.map((h) => (h.ticker === ticker ? { ...h, lockedOut: !h.lockedOut } : h))
    );
  }, []);

  const executeRebalance = useCallback(async (): Promise<{ ok: boolean; message?: string }> => {
    if (!clientId || !subscriptionActive) {
      return {
        ok: false,
        message: 'Sign in with OTP and activate your advisory plan before executing broker trades.',
      };
    }
    try {
      const res = await executeLiveRebalance({
        clientId,
        proposalId: (liveRebalanceProposal || INITIAL_REBALANCE_PROPOSAL).id,
        broker: activeBroker,
      });
      setDriftPct(0.2);
      setHoldings((prev) =>
        prev.map((h) => ({
          ...h,
          actualWeightPct: h.targetWeightPct,
        }))
      );
      setActivity((prev) => [
        {
          id: `act-${Date.now()}`,
          title: `Auto-Rebalance · ${activeStrategy.replace('Sikka ', '')}`,
          subtitle: res.message || `Dispatched via ${activeBroker}`,
          amountINR: 0,
          dateLabel: 'Today',
          monthGroup: 'Current',
          kind: 'rebalance',
          status: 'Filled',
        },
        ...prev,
      ]);
      setBatchOrders((prev) => [
        {
          id: res.broker_batch_id || `ORD-${Date.now().toString().slice(-6)}`,
          title: `Auto-Rebalance · ${activeStrategy}`,
          broker: activeBroker,
          dateLabel: 'Today',
          legsCount: (liveRebalanceProposal || INITIAL_REBALANCE_PROPOSAL).trades.length,
          filledCount: (liveRebalanceProposal || INITIAL_REBALANCE_PROPOSAL).trades.length,
          totalValueINR: 0,
          status: 'Filled',
          steps: [
            { label: 'Order Prepared', done: true },
            { label: '2FA Approved', done: true },
            { label: 'In Your Demat', done: true },
          ],
        },
        ...prev,
      ]);
      return { ok: true, message: res.message };
    } catch (err) {
      return {
        ok: false,
        message: err instanceof Error ? err.message : 'Broker execution requires active KYC & eSign.',
      };
    }
  }, [clientId, subscriptionActive, liveRebalanceProposal, activeStrategy, activeBroker]);

  const deployCash = useCallback((amountINR: number, mode: 'One-Time' | 'Monthly SIP') => {
    setNetWorthINR((prev) => prev + amountINR);
    setDriftPct((prev) => Math.max(0.6, Number((prev - 2.4).toFixed(1))));
    setActivity((prev) => [
      {
        id: `act-${Date.now()}`,
        title: mode === 'Monthly SIP' ? 'Monthly SIP Scheduled' : 'Fresh Capital Deployed',
        subtitle: 'Routed to underweight sleeves · Zero sells',
        amountINR,
        dateLabel: '02 Dec 2026',
        monthGroup: 'December 2026',
        kind: 'sip',
        status: 'Filled',
      },
      ...prev,
    ]);
  }, []);

  const harvestTaxLot = useCallback((lotId: string) => {
    setTaxLots((prev) =>
      prev.map((lot) => {
        if (lot.id !== lotId || lot.harvested) return lot;
        setLtcgUsedINR((used) => Math.min(ltcgAnnualLimitINR, used + lot.gainINR));
        setActivity((acts) => [
          {
            id: `act-${Date.now()}`,
            title: `Sec 112A Harvest · ${lot.ticker}`,
            subtitle: `Tax-free cost-basis reset · Saved ₹${lot.taxSavedINR.toLocaleString('en-IN')}`,
            amountINR: lot.gainINR,
            dateLabel: '02 Dec 2026',
            monthGroup: 'December 2026',
            kind: 'harvest',
            status: 'Settled',
          },
          ...acts,
        ]);
        return { ...lot, harvested: true };
      })
    );
  }, []);

  const updateMandate = useCallback((patch: Partial<PersonalizedMandate>) => {
    setMandate((prev) => {
      const next = { ...prev, ...patch };
      const eq =
        next.drawdownComfort === 'Conservative'
          ? 35
          : next.drawdownComfort === 'Growth'
            ? 75
            : next.horizon === '10+ Yrs'
              ? 65
              : 60;
      const gold = next.drawdownComfort === 'Conservative' ? 25 : next.drawdownComfort === 'Growth' ? 15 : 25;
      const debt = 100 - eq - gold;
      const stockCount = Math.max(10, 16 - next.excludedTickers.length);

      const horizonYrs = next.horizon === '3–5 Yrs' ? 4 : next.horizon === '5–10 Yrs' ? 7 : 12;
      void previewCustomAiPortfolio({
        capital: next.corpusINR,
        horizonYears: horizonYrs,
        drawdownComfort: next.drawdownComfort,
        excludedTickers: next.excludedTickers,
        broker: activeBroker,
      }).then((res) => {
        if (!res) return;
        setActiveBlueprintId(res.blueprint_id);
        setMandate((curr) => ({
          ...curr,
          equityPct: res.allocation.equity_pct,
          goldPct: res.allocation.gold_pct,
          debtPct: res.allocation.debt_pct,
          stockCount: res.security_count,
          estimatedDriftBandPct: res.policy.drift_corridor_pct,
        }));
      }).catch(() => {});

      return {
        ...next,
        equityPct: eq,
        goldPct: gold,
        debtPct: debt,
        stockCount,
        estimatedDriftBandPct: next.driftBandPct,
      };
    });
  }, [activeBroker]);

  const rebalanceProposal: RebalanceProposal = useMemo(
    () => ({
      ...(liveRebalanceProposal || INITIAL_REBALANCE_PROPOSAL),
      strategyName: activeStrategy,
      broker: activeBroker,
      driftBeforePct: driftPct,
    }),
    [liveRebalanceProposal, activeStrategy, activeBroker, driftPct]
  );

  const isDriftActionable = driftPct >= mandate.driftBandPct;

  const updateKycState = useCallback((patch: Partial<KycProgressState>) => {
    setKycState((prev) => ({ ...prev, ...patch }));
  }, []);

  const saveRiskProfile = useCallback((next: RiskProfileResult) => {
    setRiskProfile((prev) => {
      setPreviousRiskProfile(prev);
      return next;
    });
  }, []);

  const importCasHoldings = useCallback((pan: string, _dob: string) => {
    const cleanPan = pan.trim().toUpperCase() || 'ABCDE1234F';
    setOutsideAssets((prev) => [
      {
        id: `cas-${Date.now()}`,
        assetClass: 'Direct Stocks',
        label: `Statement Import (${cleanPan.slice(0, 5)}••••${cleanPan.slice(-1)})`,
        source: 'CAS PDF',
        syncedLabel: 'Synced just now',
        valueINR: 175000,
        countLabel: '4 holdings',
      },
      ...prev.map((row) => ({ ...row, syncedLabel: 'Synced just now' })),
    ]);
    setLastSyncedLabel('Live CAS synced · just now');
  }, []);

  const toggleSipStatus = useCallback((id: string) => {
    setSipPlans((prev) =>
      prev.map((s) =>
        s.id === id
          ? { ...s, status: s.status === 'Active' ? 'Paused' : 'Active' }
          : s
      )
    );
  }, []);

  const fixFailedSip = useCallback((id: string) => {
    setSipPlans((prev) =>
      prev.map((s) =>
        s.id === id
          ? { ...s, status: 'Active', nextDate: '12 Dec 2026', failedReason: undefined }
          : s
      )
    );
  }, []);

  const addSipPlan = useCallback(
    (basketId: 'SHIELD' | 'CORE' | 'EDGE', sipType: 'Regular' | 'Step-Up' | 'Flexible', amountINR: number) => {
      setSipPlans((prev) => [
        {
          id: `SIP-${basketId}-${Date.now().toString().slice(-4)}`,
          basketId,
          sipType,
          amountINR,
          nextDate: '15 Dec 2026',
          status: 'Active',
        },
        ...prev,
      ]);
    },
    []
  );

  const updateNotificationPrefs = useCallback((patch: Partial<NotificationPrefs>) => {
    setNotificationPrefs((prev) => ({ ...prev, ...patch }));
  }, []);

  const outsideNetWorthINR = useMemo(
    () => outsideAssets.reduce((sum, r) => sum + r.valueINR, 0),
    [outsideAssets]
  );

  const value: WealthContextValue = {
    activeTab,
    setActiveTab,
    portfolioSubTab,
    setPortfolioSubTab,
    rebalanceSheetOpen,
    openRebalanceSheet: () => setRebalanceSheetOpen(true),
    closeRebalanceSheet: () => setRebalanceSheetOpen(false),
    investSheetOpen,
    openInvestSheet: () => setInvestSheetOpen(true),
    closeInvestSheet: () => setInvestSheetOpen(false),
    selectedHoldingTicker,
    openStockDetailSheet: (ticker) => setSelectedHoldingTicker(ticker),
    closeStockDetailSheet: () => setSelectedHoldingTicker(null),
    stressTestSheetOpen,
    openStressTestSheet: () => setStressTestSheetOpen(true),
    closeStressTestSheet: () => setStressTestSheetOpen(false),
    accountSheetOpen,
    openAccountSheet: () => setAccountSheetOpen(true),
    closeAccountSheet: () => setAccountSheetOpen(false),
    onboardingOpen,
    openOnboarding: () => setOnboardingOpen(true),
    closeOnboarding: () => setOnboardingOpen(false),
    selectedBasketId,
    openBasketDetailSheet: (id) => setSelectedBasketId(id),
    closeBasketDetailSheet: () => setSelectedBasketId(null),
    healthCheckSheetOpen,
    openHealthCheckSheet: () => setHealthCheckSheetOpen(true),
    closeHealthCheckSheet: () => setHealthCheckSheetOpen(false),
    riskProfileOpen,
    openRiskProfile: () => setRiskProfileOpen(true),
    closeRiskProfile: () => setRiskProfileOpen(false),
    calculatorsOpen,
    openCalculators: () => setCalculatorsOpen(true),
    closeCalculators: () => setCalculatorsOpen(false),
    profileOpen,
    openProfile: () => setProfileOpen(true),
    closeProfile: () => setProfileOpen(false),
    notificationsOpen,
    openNotifications: () => setNotificationsOpen(true),
    closeNotifications: () => setNotificationsOpen(false),
    importCasOpen,
    openImportCas: () => setImportCasOpen(true),
    closeImportCas: () => setImportCasOpen(false),
    fundsSipOpen,
    openFundsSip: () => setFundsSipOpen(true),
    closeFundsSip: () => setFundsSipOpen(false),
    investorEducationOpen,
    openInvestorEducation: () => setInvestorEducationOpen(true),
    closeInvestorEducation: () => setInvestorEducationOpen(false),
    batchOrders,
    kycState,
    updateKycState,
    riskProfile,
    previousRiskProfile,
    saveRiskProfile,
    outsideAssets,
    outsideNetWorthINR,
    importCasHoldings,
    sipPlans,
    toggleSipStatus,
    fixFailedSip,
    addSipPlan,
    notificationPrefs,
    updateNotificationPrefs,
    lastSyncedLabel,

    isPrivacyMode,
    setIsPrivacyMode,
    togglePrivacyMode,
    requireFaceId,
    setRequireFaceId,
    hideOnLaunch,
    setHideOnLaunch,

    activeStrategy,
    setActiveStrategy,
    buildMode,
    setBuildMode,
    activeBroker,
    setActiveBroker,

    netWorthINR,
    totalGainINR,
    xirrPct,
    driftPct,
    driftBandPct: mandate.driftBandPct,
    isDriftActionable,

    holdings,
    toggleHoldingLockout,
    activity,
    rebalanceProposal,
    executeRebalance,
    deployCash,
    clientId,
    subscriptionActive,
    activeBlueprintId,

    taxLots,
    ltcgUsedINR,
    ltcgAnnualLimitINR,
    harvestTaxLot,

    mandate,
    updateMandate,

    dayGainINR,
    dayGainPct,
    dataSource,
    isRefreshing,
    refreshPortfolio,
  };

  return <WealthContext.Provider value={value}>{children}</WealthContext.Provider>;
};

export function useWealth(): WealthContextValue {
  const ctx = useContext(WealthContext);
  if (!ctx) {
    throw new Error('useWealth must be used within a WealthProvider');
  }
  return ctx;
}
