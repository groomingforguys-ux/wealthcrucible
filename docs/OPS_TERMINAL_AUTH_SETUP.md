# Ops Terminal Google Sign-In

Ops Terminal access uses Google Identity Services and the existing `ops_staff` table as an allowlist. There is no public signup and the application does not store staff passwords.

## Google Workspace Setup

1. In Google Cloud Console, configure the OAuth consent screen for the Sikka Wealth Workspace and create a Web application OAuth client.
2. Add the deployed Ops Terminal origin to the client's authorized JavaScript origins, for example `https://ops.sikkawealth.com`. No OAuth client secret or redirect URI is used by this ID-token flow.
3. Keep the Workspace hosted domain restriction enabled for `sikkawealth.com`.
4. Put the client ID in the server environment. The client ID is public and is rendered into the login page; never put a client secret in the browser.

Google's signed ID token is validated server-side for signature, audience, issuer, expiry, nonce, verified email, and hosted domain. The email must also match an active `ops_staff` row.

## Environment

Use the existing `DATABASE_URL` setting for the shared database, then configure:

```dotenv
GOOGLE_OIDC_CLIENT_ID=your-web-client-id.apps.googleusercontent.com
OPS_ALLOWED_EMAIL_DOMAIN=sikkawealth.com
OPS_SESSION_TTL_HOURS=8
OPS_LOGIN_RATE_LIMIT_PER_MINUTE=10
OPS_COOKIE_SECURE=true
OPS_ALLOWED_ORIGINS=["https://ops.sikkawealth.com"]
CORS_ALLOWED_ORIGINS=["https://ops.sikkawealth.com"]
```

The origins are JSON arrays. `OPS_ALLOWED_ORIGINS` is checked for sign-in, sign-out, and state-changing ops API requests. `CORS_ALLOWED_ORIGINS` replaces the previous wildcard credentialed CORS setting. Same-origin deployments do not need CORS for the terminal, but should still configure the public ops origin for reverse-proxy deployments. Set `OPS_COOKIE_SECURE=false` only for local HTTP development; production must use HTTPS and a secure cookie.

## Database And Staff

Apply the migration before deploying the new application:

```powershell
alembic upgrade head
```

Provision each staff member through the trusted deployment/admin environment. The command creates an active `ops_staff` allowlist row; it does not create Google accounts or passwords.

```powershell
python scripts/provision_ops_staff.py add --email person@sikkawealth.com --name "Person Name" --role TECH_ADMIN
python scripts/provision_ops_staff.py disable --email person@sikkawealth.com
python scripts/provision_ops_staff.py enable --email person@sikkawealth.com
```

Only canonical ops roles are accepted. Disabling a staff record also revokes that user's sessions; an inactive account is rejected on every request.

## Validation

Run the auth and ops route tests after migration/configuration:

```powershell
python -m pytest tests/test_ops_oidc_auth.py tests/test_crm_telemetry.py tests/test_ops_rebuild.py -q
```

The auth tests mock Google's signature verifier; production tokens are verified against Google's signing keys by `google-auth`.