# सप्तAlpha by Crucible — Native Mobile App (iOS & Android)

This directory contains the production-ready cross-platform mobile application for **सप्तAlpha by Crucible**, built with **React Native (Expo SDK 52+)** and **TypeScript** for deployment to the **Google Play Store** and **Apple App Store**.

---

## 🏛️ Mobile Architecture & Key Screens

The mobile app is completely decoupled from the landing website while retaining the **Warm Quiet Luxury** aesthetic (Linen canvas `#FAF8F3`, Midnight charcoal `#111815`, Demat emerald `#108A56`, Brushed gold `#B89047`).

### 1. The 5 Bottom Navigation Tabs
- **`Vault`**: Total Demat Net Worth (`₹42,50,000`), real-time XIRR (`+18.4%`), Daily P&L, 100% CDSL direct depository verified holdings, and active rebalance alert cards.
- **`Mandates`**: Quantitative model baskets (**Sapt SHIELD** for conservative volatility damping, **Sapt CORE** for compounders, **Sapt EDGE** for momentum alpha), plus the **Single-Stock & ESOP Lockout Configurator** (excludes company stock with quadratic knapsack redistribution).
- **`Tax Alpha`**: Section 112A ₹1,25,000 annual LTCG exemption progress meter, March Cost-Basis Reset Queue, 1-click tax-loss harvest, and Section 45(2A) FIFO audit pack export for Chartered Accountants.
- **`Committee`**: Live telemetry and dispatches from the 6 AI agents (Research, Risk, Allocation, Tax, Execution, Monitoring) + **Aladdin-style Macro Stress Simulator** (test portfolio defense under $110 Crude, RBI rate hikes, or FII flight).
- **`Demat`**: Multi-Broker OAuth 2FA connections (Zerodha Kite, Dhan, Angel One), 1-Tap Biometric Execution toggle, CKYC status, and SEBI Advisory Agreement vault.

### 2. Conversational Rebalancing (No Settings Tab)
- **No complex quant toggles**: The client's rebalancing mode—**Conservative (Volatility Damping)** vs **Momentum (Growth Focus)**—is determined conversationally through the **7-Question AI Mandate Discovery Engine** (`src/modals/DiscoveryModal.tsx`).
- **The "Worth It" Financial Gate**: Before any rebalance alert is pushed, the engine checks:
  $$\text{Projected Alpha} > \text{Round-Trip Friction (STT + DP + SEBI + Slippage)}$$
  If alpha is less than friction, the trade is automatically suppressed (`src/modals/RebalanceModal.tsx`).

---

## 🚀 How to Run Locally

### 1. Test on Physical Phone (iPhone or Android) via Expo Go
1. Install **Expo Go** from the App Store (iOS) or Play Store (Android).
2. Start the development server:
   ```bash
   cd mobile
   npm start
   ```
3. Scan the terminal QR code with your phone camera (iOS) or the Expo Go app (Android).
4. The live app will load immediately on your device with hot reloading.

### 2. Run on Android Emulator
```bash
cd mobile
npm run android
```

### 3. Run on iOS Simulator (macOS)
```bash
cd mobile
npm run ios
```

---

## 📦 Building for Google Play Store & Apple App Store

This project is configured with package identifier `com.crucible.saptalpha` in `app.json`.

### Build Android Standalone APK / AAB (Google Play Console)
```bash
npm install -g eas-cli
eas login
eas build -p android --profile production
```

### Build iOS IPA (Apple App Store / TestFlight)
```bash
eas build -p ios --profile production
```
