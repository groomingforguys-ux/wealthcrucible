import { apiUrl } from "@/lib/basketPerformanceApi";

const TOKEN_KEY = "sikka_client_jwt";
const EMAIL_KEY = "sikka_client_email";

const AWS_REGION = process.env.NEXT_PUBLIC_AWS_REGION || "ap-south-1";
const COGNITO_CLIENT_ID =
  process.env.NEXT_PUBLIC_COGNITO_CLIENT_ID || "39ki85a2c33lc5qufop2f9u5ej";
const COGNITO_ENDPOINT = `https://cognito-idp.${AWS_REGION}.amazonaws.com/`;

export interface WebClientSession {
  token: string;
  email: string;
}

export interface WebOnboardingGate {
  client_id: string;
  onboarding_status: "PENDING_KYC" | "PENDING_ESIGN" | "PENDING_IPS" | "READY_FOR_ADVICE";
  kra_status: string;
  esign_status: string;
  ips_emailed_at: string | null;
}

export function loadWebClientSession(): WebClientSession | null {
  if (typeof window === "undefined") return null;
  const token = window.sessionStorage.getItem(TOKEN_KEY) || "";
  const email = window.sessionStorage.getItem(EMAIL_KEY) || "";
  if (!token) return null;
  return { token, email };
}

export function saveWebClientSession(session: WebClientSession): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(TOKEN_KEY, session.token);
  window.sessionStorage.setItem(EMAIL_KEY, session.email);
}

export function clearWebClientSession(): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.removeItem(TOKEN_KEY);
  window.sessionStorage.removeItem(EMAIL_KEY);
}

export async function signInWebCognito(
  email: string,
  password: string
): Promise<WebClientSession> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-amz-json-1.1",
      "X-Amz-Target": "AWSCognitoIdentityProviderService.InitiateAuth",
    },
    body: JSON.stringify({
      AuthFlow: "USER_PASSWORD_AUTH",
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
    throw new Error(data?.message || data?.__type || "AWS Cognito sign-in failed.");
  }
  const session: WebClientSession = { token, email };
  saveWebClientSession(session);
  return session;
}

export async function signUpWebCognito(email: string, password: string): Promise<void> {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-amz-json-1.1",
      "X-Amz-Target": "AWSCognitoIdentityProviderService.SignUp",
    },
    body: JSON.stringify({
      ClientId: COGNITO_CLIENT_ID,
      Username: email,
      Password: password,
      UserAttributes: [{ Name: "email", Value: email }],
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.message || data?.__type || "AWS Cognito sign-up failed.");
  }
}

export async function fetchWebOnboardingStatus(token: string): Promise<WebOnboardingGate | null> {
  const res = await fetch(apiUrl("/api/v1/compliance/onboarding-status"), {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) return null;
  return res.json() as Promise<WebOnboardingGate>;
}

export async function executeWebProposal(
  proposalId: string,
  token: string
): Promise<{ proposal_id: string; status: string; executed_count?: number }> {
  const res = await fetch(
    apiUrl(`/api/v1/personalization/proposals/${encodeURIComponent(proposalId)}/execute`),
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
    }
  );
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(body?.detail || `Execution failed (${res.status})`);
  }
  return body;
}
