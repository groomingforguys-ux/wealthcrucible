import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import type { AuthSession, RiskProfileRecord } from '../types';

const TOKEN_KEY = 'sikka_mfd_cognito_token';
const EMAIL_KEY = 'sikka_mfd_cognito_email';
const GUEST_KEY = 'sikka_mfd_guest_mode';
const RISK_KEY = 'sikka_mfd_risk_profile';

const AWS_REGION = process.env.EXPO_PUBLIC_AWS_REGION || 'ap-south-1';
const COGNITO_CLIENT_ID =
  process.env.EXPO_PUBLIC_COGNITO_CLIENT_ID || '39ki85a2c33lc5qufop2f9u5ej';
const COGNITO_ENDPOINT = `https://cognito-idp.${AWS_REGION}.amazonaws.com/`;

async function setItem(key: string, val: string): Promise<void> {
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.setItem(key, val);
    }
    return;
  }
  await SecureStore.setItemAsync(key, val);
}

async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined' && window.localStorage) {
      return window.localStorage.getItem(key);
    }
    return null;
  }
  return SecureStore.getItemAsync(key);
}

async function removeItem(key: string): Promise<void> {
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined' && window.localStorage) {
      window.localStorage.removeItem(key);
    }
    return;
  }
  await SecureStore.deleteItemAsync(key);
}

export async function loadStoredSession(): Promise<AuthSession | null> {
  const isGuest = (await getItem(GUEST_KEY)) === 'true';
  if (isGuest) {
    return {
      accessToken: '',
      email: 'demo.reviewer@sikkawealth.com',
      isGuest: true,
    };
  }
  const token = await getItem(TOKEN_KEY);
  const email = (await getItem(EMAIL_KEY)) || '';
  if (!token) return null;
  return { accessToken: token, email, isGuest: false };
}

export async function saveSession(session: AuthSession): Promise<void> {
  if (session.isGuest) {
    await removeItem(TOKEN_KEY);
    await setItem(GUEST_KEY, 'true');
    await setItem(EMAIL_KEY, session.email);
    return;
  }
  await removeItem(GUEST_KEY);
  await setItem(TOKEN_KEY, session.accessToken);
  await setItem(EMAIL_KEY, session.email);
}

export async function clearStoredSession(): Promise<void> {
  await removeItem(TOKEN_KEY);
  await removeItem(EMAIL_KEY);
  await removeItem(GUEST_KEY);
}

export async function loadStoredRiskProfile(): Promise<RiskProfileRecord | null> {
  const raw = await getItem(RISK_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as RiskProfileRecord;
  } catch {
    return null;
  }
}

export async function saveStoredRiskProfile(record: RiskProfileRecord): Promise<void> {
  await setItem(RISK_KEY, JSON.stringify(record));
}

export async function clearStoredRiskProfile(): Promise<void> {
  await removeItem(RISK_KEY);
}

export async function signInWithCognito(
  email: string,
  password: string
): Promise<AuthSession> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.InitiateAuth',
    },
    body: JSON.stringify({
      AuthFlow: 'USER_PASSWORD_AUTH',
      ClientId: COGNITO_CLIENT_ID,
      AuthParameters: {
        USERNAME: email.trim().toLowerCase(),
        PASSWORD: password,
      },
    }),
  });
  const data = await res.json().catch(() => ({}));
  const token =
    data?.AuthenticationResult?.IdToken ||
    data?.AuthenticationResult?.AccessToken;
  if (!res.ok || !token) {
    throw new Error(
      data?.message || data?.__type || 'Unable to sign in. Check your email and password.'
    );
  }
  const session: AuthSession = {
    accessToken: token,
    email: email.trim().toLowerCase(),
    isGuest: false,
  };
  await saveSession(session);
  return session;
}

export async function signUpWithCognito(
  email: string,
  password: string
): Promise<{ email: string; confirmed: boolean }> {
  const cleanEmail = email.trim().toLowerCase();
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.SignUp',
    },
    body: JSON.stringify({
      ClientId: COGNITO_CLIENT_ID,
      Username: cleanEmail,
      Password: password,
      UserAttributes: [{ Name: 'email', Value: cleanEmail }],
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      data?.message || data?.__type || 'Unable to create account right now.'
    );
  }
  return { email: cleanEmail, confirmed: Boolean(data?.UserConfirmed) };
}

export async function confirmSignUpWithCognito(
  email: string,
  code: string
): Promise<void> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.ConfirmSignUp',
    },
    body: JSON.stringify({
      ClientId: COGNITO_CLIENT_ID,
      Username: email.trim().toLowerCase(),
      ConfirmationCode: code.trim(),
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      data?.message || data?.__type || 'Verification code could not be confirmed.'
    );
  }
}
