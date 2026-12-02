/**
 * Country configuration: source of truth for phone validation and currency.
 * Kept here so every layer (frontend, backend, API docs) uses the same data.
 * No hardcoded country/currency strings scattered across the codebase.
 */
export type CountryConfig = {
  code: string         // ISO 3166-1 alpha-2, e.g. "NG", "US", "GB"
  name: string         // e.g. "Nigeria", "United States", "United Kingdom"
  dial_code: string    // e.g. "+234", "+1", "+44"
  phone_regex: RegExp  // validated against the raw user input (kept simple: +? and digits)
  currency_code: string // e.g. "NGN", "USD", "EUR"
  currency_name: string // e.g. "Naira", "US Dollar", "Euro"
}

// Default countries that match the currencies already used in the system.
// Add more as the platform expands.
export const COUNTRIES: CountryConfig[] = [
  {
    code: "NG",
    name: "Nigeria",
    dial_code: "+234",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "NGN",
    currency_name: "Naira",
  },
  {
    code: "US",
    name: "United States",
    dial_code: "+1",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "USD",
    currency_name: "US Dollar",
  },
  {
    code: "GB",
    name: "United Kingdom",
    dial_code: "+44",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "GBP",
    currency_name: "British Pound",
  },
  {
    code: "KE",
    name: "Kenya",
    dial_code: "+254",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "KES",
    currency_name: "Kenyan Shilling",
  },
  {
    code: "GH",
    name: "Ghana",
    dial_code: "+233",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "GHS",
    currency_name: "Ghana Cedi",
  },
  {
    code: "ZA",
    name: "South Africa",
    dial_code: "+27",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "ZAR",
    currency_name: "South African Rand",
  },
  {
    code: "IN",
    name: "India",
    dial_code: "+91",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "INR",
    currency_name: "Indian Rupee",
  },
  {
    code: "CA",
    name: "Canada",
    dial_code: "+1",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "CAD",
    currency_name: "Canadian Dollar",
  },
  {
    code: "AU",
    name: "Australia",
    dial_code: "+61",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "AUD",
    currency_name: "Australian Dollar",
  },
  {
    code: "EG",
    name: "Egypt",
    dial_code: "+20",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "EGP",
    currency_name: "Egyptian Pound",
  },
  {
    code: "MA",
    name: "Morocco",
    dial_code: "+212",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "MAD",
    currency_name: "Moroccan Dirham",
  },
  {
    code: "ET",
    name: "Ethiopia",
    dial_code: "+251",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "ETB",
    currency_name: "Ethiopian Birr",
  },
  {
    code: "TZ",
    name: "Tanzania",
    dial_code: "+255",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "TZS",
    currency_name: "Tanzanian Shilling",
  },
  {
    code: "UG",
    name: "Uganda",
    dial_code: "+256",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "UGX",
    currency_name: "Ugandan Shilling",
  },
  {
    code: "SN",
    name: "Senegal",
    dial_code: "+221",
    phone_regex: /^\+?[0-9]{7,15}$/,
    currency_code: "XOF",
    currency_name: "West African CFA Franc",
  },
]

// Map from currency code → CountryConfig (single source of truth for currency→country).
export const CURRENCY_TO_COUNTRY: Record<string, CountryConfig> = COUNTRIES.reduce(
  (acc, c) => {
    acc[c.currency_code] = c
    return acc
  },
  {} as Record<string, CountryConfig>,
)

// Helper: get the CountryConfig for a given currency code (used by backend/other services).
export function getCountryByCurrency(currencyCode: string): CountryConfig | undefined {
  return CURRENCY_TO_COUNTRY[currencyCode]
}

// Helper: get the CountryConfig for a given ISO country code.
export function getCountryByCode(countryCode: string): CountryConfig | undefined {
  return COUNTRIES.find((c) => c.code === countryCode || c.name.toLowerCase() === countryCode.toLowerCase())
}

// Normalise a raw phone string: strip everything except digits and +, then test against the regex.
export function normalisePhone(raw: string): string {
  return raw.replace(/[\s\-\(\)]/g, "").trim()
}

// Validate a raw phone string using the country‑specific regex.
export function validatePhone(raw: string, countryCode: string): { valid: boolean; formatted?: string; error?: string } {
  const country = getCountryByCode(countryCode)
  if (!country) return { valid: false, error: "Unknown country code" }

  const cleaned = normalisePhone(raw)
  const regexOk = country.phone_regex.test(cleaned)

  if (!regexOk) {
    return {
      valid: false,
      error: `Phone must be ${country.dial_code} followed by 7–15 digits (e.g. ${country.dial_code}12345678)`,
    }
  }

  return { valid: true, formatted: cleaned }
}
