import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const TOKEN_KEY = 'sikka_cognito_access_token';
const EMAIL_KEY = 'sikka_cognito_user_email';

const AWS_REGION = process.env.EXPO_PUBLIC_AWS_REGION || 'ap-south-1';
const COGNITO_CLIENT_ID = process.env.EXPO_PUBLIC_COGNITO_CLIENT_ID || '';
const COGNITO_ENDPOINT = `https://cognito-idp.${AWS_REGION}.amazonaws.com/`;

export interface AuthSession {
  accessToken: string;
  email: string;
}

async function setItem(key: string, val: string): Promise<void> {
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined' && window.sessionStorage) {
      window.sessionStorage.setItem(key, val);
    }
    return;
  }
  await SecureStore.setItemAsync(key, val);
}

async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined' && window.sessionStorage) {
      return window.sessionStorage.getItem(key);
    }
    return null;
  }
  return SecureStore.getItemAsync(key);
}

async function removeItem(key: string): Promise<void> {
  if (Platform.OS === 'web') {
    if (typeof window !== 'undefined' && window.sessionStorage) {
      window.sessionStorage.removeItem(key);
    }
    return;
  }
  await SecureStore.deleteItemAsync(key);
}

export async function loadStoredSession(): Promise<AuthSession | null> {
  const token = await getItem(TOKEN_KEY);
  const email = (await getItem(EMAIL_KEY)) || '';
  if (!token) return null;
  return { accessToken: token, email };
}

export async function saveSession(session: AuthSession): Promise<void> {
  await setItem(TOKEN_KEY, session.accessToken);
  await setItem(EMAIL_KEY, session.email);
}

export async function clearStoredSession(): Promise<void> {
  await removeItem(TOKEN_KEY);
  await removeItem(EMAIL_KEY);
}

export async function signInWithCognito(email: string, password: string): Promise<AuthSession> {
  if (!COGNITO_CLIENT_ID) {
    throw new Error('AWS Cognito is not configured (set EXPO_PUBLIC_COGNITO_CLIENT_ID), or paste a verified Cognito Bearer JWT.');
  }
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
        USERNAME: email,
        PASSWORD: password,
      },
    }),
  });
  const data = await res.json().catch(() => ({}));
  const token = data?.AuthenticationResult?.IdToken || data?.AuthenticationResult?.AccessToken;
  if (!res.ok || !token) {
    throw new Error(data?.message || data?.__type || 'AWS Cognito sign-in failed');
  }
  const session: AuthSession = { accessToken: token, email };
  await saveSession(session);
  return session;
}

export async function signUpWithCognito(email: string, password: string): Promise<AuthSession> {
  if (!COGNITO_CLIENT_ID) {
    throw new Error('AWS Cognito is not configured (set EXPO_PUBLIC_COGNITO_CLIENT_ID).');
  }
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.SignUp',
    },
    body: JSON.stringify({
      ClientId: COGNITO_CLIENT_ID,
      Username: email,
      Password: password,
      UserAttributes: [{ Name: 'email', Value: email }],
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.message || data?.__type || 'AWS Cognito sign-up failed');
  }
  throw new Error('Account created in AWS Cognito. Confirm your email/OTP, then sign in.');
}
