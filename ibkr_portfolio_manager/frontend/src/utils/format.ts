export const FX_TO_CHF: Record<string, number> = {
  CHF: 1.0,
  USD: 0.88,
  EUR: 0.95,
  GBP: 1.12,
  INR: 0.0105,
};

export function formatChf(value: number | null | undefined, decimals = 2): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return 'CHF 0.00';
  return (
    'CHF ' +
    num.toLocaleString('de-CH', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })
  );
}

export function formatMoney(
  value: number | null | undefined,
  currency = 'CHF',
  decimals = 2,
): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return `${currency} 0.00`;
  if (currency === 'INR') {
    return (
      '₹ ' +
      num.toLocaleString('en-IN', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      })
    );
  }
  return (
    `${currency} ` +
    num.toLocaleString('de-CH', {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })
  );
}

export function formatSignedMoney(
  value: number | null | undefined,
  currency = 'CHF',
  decimals = 2,
): string {
  const num = Number(value ?? 0);
  const sign = num > 0 ? '+' : num < 0 ? '−' : '';
  return `${sign}${formatMoney(Math.abs(num), currency, decimals)}`;
}

export function formatPercent(value: number | null | undefined, decimals = 2, signed = false): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return '0.00%';
  const prefix = signed && num > 0 ? '+' : '';
  return `${prefix}${num.toFixed(decimals)}%`;
}

export function formatCompactNumber(value: number | null | undefined): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return '0';
  return num.toLocaleString('de-CH', { maximumFractionDigits: 0 });
}

export function formatFileSize(bytes?: number): string {
  if (!bytes || bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(units.length - 1, Math.floor(Math.log(bytes) / Math.log(1024)));
  return `${(bytes / 1024 ** idx).toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export function approxChf(balance: number, currency: string, liveRates?: Record<string, number>): number {
  const key = currency.toUpperCase();
  const rate = liveRates?.[key] ?? FX_TO_CHF[key] ?? 1.0;
  return balance * rate;
}

export function extractAssetCategoryLabel(category: string): string {
  const map: Record<string, string> = {
    cash: 'Liquid Cash',
    pension_pillar_3a: 'Pillar 3a',
    investment: 'Investment',
    real_estate: 'Real Estate',
    other: 'Other',
  };
  return map[category] ?? category;
}

export function extractPurposeLabel(purpose: string): string {
  const map: Record<string, string> = {
    investable_wealth: 'Investable',
    emergency_fund: 'Emergency Fund',
    pillar_3a: 'Pillar 3a',
    education_fund: "Son's Education",
    house_reserve: 'House Reserve',
    india_earmarked: 'India Earmarked',
    ulip_locked: 'Locked ULIP',
    illiquid_real_estate: 'Real Estate',
    other: 'Other',
  };
  return map[purpose] ?? purpose;
}

export function extractRemittanceCategoryLabel(category: string): string {
  const map: Record<string, string> = {
    invest_house: 'NRE House Fund',
    family_support: 'Family Support',
    savings: 'General Savings',
  };
  return map[category] ?? category;
}
