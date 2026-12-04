import React, { createContext, useCallback, useContext, useMemo, useState } from 'react';
import {
  fetchLiveModelPortfolio,
  fetchLiveRebalance,
  INITIAL_ACTIVITY,
  INITIAL_HOLDINGS,
  INITIAL_REBALANCE_PROPOSAL,
  INITIAL_TAX_LOTS,
} from '../services/wealthApi';
import {
  ActivityEvent,
  BatchOrderRecord,
  BrokerId,
  BuildMode,
  PersonalizedMandate,
  PortfolioHolding,
  PortfolioSubTab,
  RebalanceProposal,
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
  batchOrders: BatchOrderRecord[];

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
  executeRebalance: () => void;
  deployCash: (amountINR: number, mode: 'One-Time' | 'Monthly SIP') => void;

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
  const [batchOrders, setBatchOrders] = useState<BatchOrderRecord[]>([
    {
      id: 'ORD-2026-1128',
      title: 'Auto-Rebalance · Sikka CORE',
      broker: 'Zerodha',
      dateLabel: '28 Nov 2026',
      legsCount: 6,
      filledCount: 6,
      totalValueINR: 84200,
      status: 'Filled',
      steps: [
        { label: 'Order Placed', done: true },
        { label: 'Broker 2FA', done: true },
        { label: 'CDSL Settled', done: true },
      ],
    },
    {
      id: 'ORD-2026-1105',
      title: 'Monthly SIP · Underweight Route',
      broker: 'Zerodha',
      dateLabel: '05 Nov 2026',
      legsCount: 4,
      filledCount: 4,
      totalValueINR: 50000,
      status: 'Filled',
      steps: [
        { label: 'Order Placed', done: true },
        { label: 'Broker 2FA', done: true },
        { label: 'CDSL Settled', done: true },
      ],
    },
  ]);

  const [isPrivacyMode, setIsPrivacyMode] = useState(false);
  const [requireFaceId, setRequireFaceId] = useState(true);
  const [hideOnLaunch, setHideOnLaunch] = useState(false);

  const [activeStrategy, setActiveStrategy] = useState('Sikka CORE');
  const [buildMode, setBuildMode] = useState<BuildMode>('curated');
  const [activeBroker, setActiveBroker] = useState<BrokerId>('Zerodha');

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
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [dataSource, setDataSource] = useState<'live' | 'cached'>('cached');

  const dayGainINR = useMemo(() => {
    const total = holdings.reduce((acc, h) => acc + h.shares * h.currentPrice, 0);
    return Math.round(total * 0.0074);
  }, [holdings]);

  const dayGainPct = 0.74;

  const refreshPortfolio = useCallback(async () => {
    setIsRefreshing(true);
    try {
      const [liveHoldings] = await Promise.all([
        fetchLiveModelPortfolio(),
        fetchLiveRebalance(),
      ]);
      if (liveHoldings && liveHoldings.length > 0) {
        setHoldings((prev) => {
          const lockedSet = new Set(prev.filter((h) => h.lockedOut).map((h) => h.ticker));
          return liveHoldings.map((h) => ({
            ...h,
            lockedOut: lockedSet.has(h.ticker) || h.lockedOut,
          }));
        });
        setDataSource('live');
      }
    } catch {
      setDataSource('cached');
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  const togglePrivacyMode = useCallback(() => {
    setIsPrivacyMode((prev) => !prev);
  }, []);

  const toggleHoldingLockout = useCallback((ticker: string) => {
    setHoldings((prev) =>
      prev.map((h) => (h.ticker === ticker ? { ...h, lockedOut: !h.lockedOut } : h))
    );
  }, []);

  const executeRebalance = useCallback(() => {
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
        subtitle: '6 whole-share legs filled · CDSL',
        amountINR: 59764,
        dateLabel: '02 Dec 2026',
        monthGroup: 'December 2026',
        kind: 'rebalance',
        status: 'Filled',
      },
      ...prev,
    ]);
    setBatchOrders((prev) => [
      {
        id: `ORD-${Date.now().toString().slice(-6)}`,
        title: `Auto-Rebalance · ${activeStrategy}`,
        broker: activeBroker,
        dateLabel: '02 Dec 2026',
        legsCount: 6,
        filledCount: 6,
        totalValueINR: 59764,
        status: 'Filled',
        steps: [
          { label: 'Order Placed', done: true },
          { label: 'Broker 2FA', done: true },
          { label: 'CDSL Settled', done: true },
        ],
      },
      ...prev,
    ]);
  }, [activeStrategy, activeBroker]);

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
      return {
        ...next,
        equityPct: eq,
        goldPct: gold,
        debtPct: debt,
        stockCount,
        estimatedDriftBandPct: next.driftBandPct,
      };
    });
  }, []);

  const rebalanceProposal: RebalanceProposal = useMemo(
    () => ({
      ...INITIAL_REBALANCE_PROPOSAL,
      strategyName: activeStrategy,
      broker: activeBroker,
      driftBeforePct: driftPct,
    }),
    [activeStrategy, activeBroker, driftPct]
  );

  const isDriftActionable = driftPct >= mandate.driftBandPct;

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
    batchOrders,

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
