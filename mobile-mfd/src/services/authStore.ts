import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';
import type { AuthSession, RiskProfileRecord } from '../types';

const ID_TOKEN_KEY = 'sikka_mfd_cognito_token';
const ACCESS_TOKEN_KEY = 'sikka_mfd_cognito_access_token';
const EMAIL_KEY = 'sikka_mfd_cognito_email';
const NAME_KEY = 'sikka_mfd_profile_name';
const PHONE_KEY = 'sikka_mfd_profile_phone';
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
      name: 'Guest Reviewer',
      isGuest: true,
      isCognitoAuthed: false,
    };
  }
  const idToken = (await getItem(ID_TOKEN_KEY)) || '';
  const cognitoAccessToken = (await getItem(ACCESS_TOKEN_KEY)) || undefined;
  const email = (await getItem(EMAIL_KEY)) || '';
  const name = (await getItem(NAME_KEY)) || undefined;
  const phone = (await getItem(PHONE_KEY)) || undefined;

  if (idToken) {
    return {
      accessToken: idToken,
      cognitoAccessToken,
      email,
      name,
      phone,
      isGuest: false,
      isCognitoAuthed: true,
    };
  }
  // Persist saved profile sessions created during onboarding lead-save
  if (email) {
    return {
      accessToken: '',
      email,
      name,
      phone,
      isGuest: false,
      isCognitoAuthed: false,
    };
  }
  return null;
}

export async function saveSession(session: AuthSession): Promise<void> {
  if (session.isGuest) {
    await removeItem(ID_TOKEN_KEY);
    await removeItem(ACCESS_TOKEN_KEY);
    await removeItem(NAME_KEY);
    await removeItem(PHONE_KEY);
    await setItem(GUEST_KEY, 'true');
    await setItem(EMAIL_KEY, session.email);
    return;
  }
  await removeItem(GUEST_KEY);
  await setItem(EMAIL_KEY, session.email);
  if (session.name) {
    await setItem(NAME_KEY, session.name);
  } else {
    await removeItem(NAME_KEY);
  }
  if (session.phone) {
    await setItem(PHONE_KEY, session.phone);
  } else {
    await removeItem(PHONE_KEY);
  }
  if (session.accessToken) {
    await setItem(ID_TOKEN_KEY, session.accessToken);
  } else {
    await removeItem(ID_TOKEN_KEY);
  }
  if (session.cognitoAccessToken) {
    await setItem(ACCESS_TOKEN_KEY, session.cognitoAccessToken);
  } else {
    await removeItem(ACCESS_TOKEN_KEY);
  }
}

export async function clearStoredSession(): Promise<void> {
  await removeItem(ID_TOKEN_KEY);
  await removeItem(ACCESS_TOKEN_KEY);
  await removeItem(EMAIL_KEY);
  await removeItem(NAME_KEY);
  await removeItem(PHONE_KEY);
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
  const idToken: string | undefined = data?.AuthenticationResult?.IdToken;
  const cognitoAccessToken: string | undefined =
    data?.AuthenticationResult?.AccessToken;
  const bearerToken = idToken || cognitoAccessToken;
  if (!res.ok || !bearerToken) {
    throw new Error(
      data?.message || data?.__type || 'Unable to sign in. Check your email and password.'
    );
  }
  const session: AuthSession = {
    accessToken: bearerToken,
    cognitoAccessToken,
    email: email.trim().toLowerCase(),
    isGuest: false,
    isCognitoAuthed: true,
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

export async function forgotPasswordWithCognito(email: string): Promise<void> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.ForgotPassword',
    },
    body: JSON.stringify({
      ClientId: COGNITO_CLIENT_ID,
      Username: email.trim().toLowerCase(),
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      data?.message || data?.__type || 'Unable to send password reset code.'
    );
  }
}

export async function confirmForgotPasswordWithCognito(
  email: string,
  code: string,
  newPassword: string
): Promise<void> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.ConfirmForgotPassword',
    },
    body: JSON.stringify({
      ClientId: COGNITO_CLIENT_ID,
      Username: email.trim().toLowerCase(),
      ConfirmationCode: code.trim(),
      Password: newPassword,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      data?.message || data?.__type || 'Unable to reset password right now.'
    );
  }
}

export async function deleteCognitoUser(cognitoAccessToken: string): Promise<void> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-amz-json-1.1',
      'X-Amz-Target': 'AWSCognitoIdentityProviderService.DeleteUser',
    },
    body: JSON.stringify({
      AccessToken: cognitoAccessToken,
    }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(
      data?.message || data?.__type || 'Unable to delete account credentials right now.'
    );
  }
}
