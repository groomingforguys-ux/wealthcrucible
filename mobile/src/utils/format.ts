export interface FormatINROptions {
  compact?: boolean;
  signed?: boolean;
  decimals?: number;
}

/**
 * Formats an amount in Indian Rupee numbering (e.g. ₹15,42,800, ₹1.25L, ₹1.42 Cr).
 */
export function formatINR(amount: number, opts: FormatINROptions = {}): string {
  const { compact = false, signed = false, decimals } = opts;
  const abs = Math.abs(amount);
  const signPrefix = amount < 0 ? '-' : signed && amount > 0 ? '+' : '';

  if (compact) {
    if (abs >= 1_00_00_000) {
      const cr = abs / 1_00_00_000;
      return `${signPrefix}₹${cr.toFixed(decimals ?? 2)} Cr`;
    }
    if (abs >= 1_00_000) {
      const lakhs = abs / 1_00_000;
      return `${signPrefix}₹${lakhs.toFixed(decimals ?? 2)}L`;
    }
  }

  const formatted = Math.round(abs).toLocaleString('en-IN');
  return `${signPrefix}₹${formatted}`;
}

export function formatPct(value: number, signed = true, decimals = 1): string {
  const sign = value > 0 && signed ? '+' : '';
  return `${sign}${value.toFixed(decimals)}%`;
}

export function formatShares(shares: number): string {
  return `${shares.toLocaleString('en-IN')} sh`;
}
