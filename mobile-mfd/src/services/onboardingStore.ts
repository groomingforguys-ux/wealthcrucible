import AsyncStorage from '@react-native-async-storage/async-storage';
import type {
  ActivationChecklistState,
  ConsentRecord,
  PendingOrderRecord,
  SuitabilityDraft,
} from '../types';

const DRAFT_KEY = 'sikka_mfd_suitability_draft_v1';
const ONBOARDING_DONE_KEY = 'sikka_mfd_onboarding_done_v1';
const CHECKLIST_KEY = 'sikka_mfd_activation_checklist_v1';
const PENDING_ORDER_KEY = 'sikka_mfd_pending_order_v1';
const CONSENT_RECORDS_KEY = 'sikka_mfd_consent_records_v1';

export const DEFAULT_SUITABILITY_DRAFT: SuitabilityDraft = {
  goals: [],
  sipInr: 25000,
  lumpsumInr: 100000,
  investmentMode: 'Both',
};

export const DEFAULT_CHECKLIST: ActivationChecklistState = {
  suitabilityDone: false,
  casUploaded: false,
  callBooked: false,
  basketReviewed: false,
  dismissed: false,
};

export async function loadSuitabilityDraft(): Promise<SuitabilityDraft> {
  try {
    const raw = await AsyncStorage.getItem(DRAFT_KEY);
    if (!raw) return DEFAULT_SUITABILITY_DRAFT;
    const parsed = JSON.parse(raw) as Partial<SuitabilityDraft>;
    return {
      ...DEFAULT_SUITABILITY_DRAFT,
      ...parsed,
      goals: Array.isArray(parsed.goals) ? parsed.goals : [],
    };
  } catch {
    return DEFAULT_SUITABILITY_DRAFT;
  }
}

export async function saveSuitabilityDraft(draft: SuitabilityDraft): Promise<void> {
  try {
    await AsyncStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
  } catch {
    // Non-blocking storage fallback
  }
}

export async function clearSuitabilityDraft(): Promise<void> {
  try {
    await AsyncStorage.removeItem(DRAFT_KEY);
  } catch {
    // Ignore
  }
}

export async function loadOnboardingComplete(): Promise<boolean> {
  try {
    return (await AsyncStorage.getItem(ONBOARDING_DONE_KEY)) === 'true';
  } catch {
    return false;
  }
}

export async function saveOnboardingComplete(done: boolean): Promise<void> {
  try {
    if (done) {
      await AsyncStorage.setItem(ONBOARDING_DONE_KEY, 'true');
    } else {
      await AsyncStorage.removeItem(ONBOARDING_DONE_KEY);
    }
  } catch {
    // Ignore
  }
}

export async function loadChecklistState(): Promise<ActivationChecklistState> {
  try {
    const raw = await AsyncStorage.getItem(CHECKLIST_KEY);
    if (!raw) return DEFAULT_CHECKLIST;
    return {
      ...DEFAULT_CHECKLIST,
      ...(JSON.parse(raw) as Partial<ActivationChecklistState>),
    };
  } catch {
    return DEFAULT_CHECKLIST;
  }
}

export async function saveChecklistState(
  state: ActivationChecklistState
): Promise<void> {
  try {
    await AsyncStorage.setItem(CHECKLIST_KEY, JSON.stringify(state));
  } catch {
    // Ignore
  }
}

export async function loadPendingOrder(): Promise<PendingOrderRecord | null> {
  try {
    const raw = await AsyncStorage.getItem(PENDING_ORDER_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as PendingOrderRecord;
  } catch {
    return null;
  }
}

export async function savePendingOrder(
  order: PendingOrderRecord
): Promise<void> {
  try {
    await AsyncStorage.setItem(PENDING_ORDER_KEY, JSON.stringify(order));
  } catch {
    // Ignore
  }
}

export async function clearPendingOrder(): Promise<void> {
  try {
    await AsyncStorage.removeItem(PENDING_ORDER_KEY);
  } catch {
    // Ignore
  }
}

export async function loadConsentRecords(): Promise<ConsentRecord[]> {
  try {
    const raw = await AsyncStorage.getItem(CONSENT_RECORDS_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as ConsentRecord[]) : [];
  } catch {
    return [];
  }
}

export async function saveConsentRecords(records: ConsentRecord[]): Promise<void> {
  try {
    await AsyncStorage.setItem(CONSENT_RECORDS_KEY, JSON.stringify(records));
  } catch {
    // Non-blocking storage fallback
  }
}

export async function clearConsentRecords(): Promise<void> {
  try {
    await AsyncStorage.removeItem(CONSENT_RECORDS_KEY);
  } catch {
    // Ignore
  }
}
