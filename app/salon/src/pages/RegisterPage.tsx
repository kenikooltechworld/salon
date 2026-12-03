import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Alert,
  Box,
  Button,
  Card,
  Input,
  NativeSelect,
  SimpleGrid,
  Text,
} from "@chakra-ui/react";
import { AuthHeader } from "@/components/auth/AuthHeader";
import { TrustIndicators } from "@/components/auth/TrustIndicators";
import { useRegisterSalon } from "@/hooks/useRegistration";
import { toaster } from "@/components/ui/toaster";
import { COUNTRIES, getCountryByCode, validatePhone, normalisePhone } from "@/lib/constants/countries";
import { getApiErrorMessage, validateEmail, validatePassword } from "@/lib/utils/auth-validation";

const DEFAULT_COUNTRY_CODE = "NG";

export type RegisterFormValues = {
  salon_name: string;
  owner_name: string;
  email: string;
  phone: string;
  country_code: string;
  password: string;
  address: string;
  bank_account: string | undefined;
  referral_code: string | undefined;
};

export default function RegisterPage() {
  const navigate = useNavigate();
  const registerMutation = useRegisterSalon();
  const [error, setError] = useState("");
  const [form, setForm] = useState<RegisterFormValues>({
    salon_name: "",
    owner_name: "",
    email: "",
    phone: "",
    country_code: DEFAULT_COUNTRY_CODE,
    password: "",
    address: "",
    bank_account: "",
    referral_code: "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const countryOptions = COUNTRIES.map(
    (c) => <option key={c.code} value={c.code}>{c.name} ({c.dial_code})</option>
  );

  const selectedCountry = getCountryByCode(form.country_code);
  const phonePlaceholder = selectedCountry
    ? `${selectedCountry.dial_code} 123 456 7890`
    : "+234 123 456 7890";

  const validate = (name: string, value: string) => {
    const v = value.trim();
    if (name === "email") return !v ? "Email is required" : !validateEmail(v) ? "Enter a valid email address" : "";
    if (name === "phone") {
      if (!v) return "Phone number is required";
      const ok = validatePhone(v, form.country_code);
      return ok.valid ? "" : (ok.error || "Enter a valid phone number");
    }
    if (name === "salon_name") return !v ? "Salon name is required" : v.length < 3 ? "Salon name must be at least 3 characters" : v.length > 255 ? "Salon name is too long" : "";
    if (name === "owner_name") return !v ? "Owner name is required" : v.length < 2 ? "Owner name must be at least 2 characters" : v.length > 255 ? "Owner name is too long" : "";
    if (name === "password") return !value ? "Password is required" : validatePassword(value) || "";
    if (name === "address") return !v ? "Address is required" : v.length < 5 ? "Address must be at least 5 characters" : v.length > 500 ? "Address is too long" : "";
    if (name === "bank_account") return v.length > 50 ? "Bank account is too long" : "";
    if (name === "referral_code") return v.length > 64 ? "Referral code is too long" : "";
    return "";
  };

  const onChange = (name: keyof RegisterFormValues, value: string) => {
    setForm((p) => ({ ...p, [name]: value }));
    const msg = validate(name, value);
    setErrors((p) => {
      const n = { ...p };
      if (msg) n[name] = msg; else delete n[name];
      return n;
    });
    // Changing country invalidates a previously-entered phone number.
    if (name === "country_code" && form.phone.trim()) {
      const phoneMsg = validate("phone", form.phone);
      setErrors((p) => {
        const n = { ...p };
        if (phoneMsg) n.phone = phoneMsg; else delete n.phone;
        return n;
      });
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const next: Record<string, string> = {};
    ["salon_name", "owner_name", "email", "phone", "country_code"].forEach((k) => {
      const m = validate(k, String((form as any)[k] ?? ""));
      if (m) next[k] = m;
    });
    if (Object.keys(next).length) {
      setErrors(next);
      setError("Please fix the highlighted fields.");
      return;
    }

    const normalized = {
      ...form,
      salon_name: form.salon_name.trim(),
      owner_name: form.owner_name.trim(),
      email: form.email.trim().toLowerCase(),
      phone: normalisePhone(form.phone),
      country_code: form.country_code,
      address: form.address.trim(),
      bank_account: form.bank_account?.trim() || undefined,
      referral_code: form.referral_code?.trim() || undefined,
    };

    try {
      const response = await registerMutation.mutateAsync(normalized);
      if (response?.success !== false) {
        const pending = response?.data?.pending_verification || response?.data?.requires_verification;
        toaster.create({
          title: pending ? "Verification pending" : "Verification code sent",
          description: pending
            ? "This email is already pending verification. We sent a new code."
            : "Check your email for the 6-digit code.",
          type: pending ? "warning" : "success",
        });
        navigate(`/auth/verify?email=${encodeURIComponent(normalized.email)}`);
      }
    } catch (err: any) {
      const msg = getApiErrorMessage(err, "Failed to register. Please try again.");
      setError(msg);
      toaster.create({ title: "Registration Failed", description: msg, type: "error" });
    }
  };

  const field = (name: keyof RegisterFormValues, label: string, type = "text", placeholder = "", required = false, fullWidth = false) => {
    if (name === "country_code") {
      return (
        <Box mb={2} gridColumn={fullWidth ? "1 / -1" : undefined}>
          <Text fontSize="sm" fontWeight="medium" mb="2">{label}</Text>
          <NativeSelect.Root disabled={registerMutation.isPending}>
            <NativeSelect.Field value={form.country_code} onChange={(e) => onChange(name, e.target.value as string)}>
              <option value="">Select Country</option>
              {countryOptions}
            </NativeSelect.Field>
            <NativeSelect.Indicator />
          </NativeSelect.Root>
          {errors[name] && <Text fontSize="xs" color="red.500" mt="1">{errors[name]}</Text>}
        </Box>
      );
    }
    return (
      <Box mb={2} gridColumn={fullWidth ? "1 / -1" : undefined}>
        <Text fontSize="sm" fontWeight="medium" mb="2">{label}</Text>
        <Input
          type={type}
          value={String((form as any)[name] ?? "")}
          onChange={(e) => onChange(name, e.target.value)}
          onBlur={(e) => onChange(name, e.target.value)}
          placeholder={placeholder}
          disabled={registerMutation.isPending}
          borderColor={errors[name] ? "red.500" : undefined}
          aria-invalid={!!errors[name]}
          required={required}
        />
        {errors[name] && <Text fontSize="xs" color="red.500" mt="1">{errors[name]}</Text>}
      </Box>
    );
  };

  return (
    <Card.Root shadow="lg">
      <Card.Body p={{ base: "6", md: "10" }}>
        <AuthHeader title="Create Your Salon Account" subtitle="Join thousands of salon owners managing their business with Kenikool" />
        {error && (
          <Alert.Root status="error" mb="6">
            <Alert.Indicator /><Alert.Description>{error}</Alert.Description>
          </Alert.Root>
        )}
        <Box as="form" onSubmit={handleSubmit} {...({ noValidate: true } as any)}>
          <SimpleGrid columns={{ base: 1, md: 2 }} gapX={6} gapY={2}>
            {field("salon_name", "Salon Name *", "text", "Enter your salon name", true, true)}
            {field("owner_name", "Owner Name *", "text", "Enter your full name", true, true)}
            {field("email", "Email *", "email", "your@email.com", true)}
            {field("country_code", "Country *", "", "", true)}
            {field("phone", "Phone *", "text", phonePlaceholder, true)}
            {field("address", "Address *", "", "Enter your salon address", true, true)}
            {field("bank_account", "Bank Account (Optional)", "text", "Bank account number")}
            {field("referral_code", "Referral Code (Optional)", "text", "Referral code")}
          </SimpleGrid>
          <Button type="submit" colorPalette="brand" w="full" loading={registerMutation.isPending} mt={4}>Create Account</Button>
        </Box>
        <Text mt="6" textAlign="center" fontSize="sm" color="fg.muted">
          Already have an account? <Link to="/auth/login"><Text as="span" color="brand.500" fontWeight="medium">Sign in</Text></Link>
        </Text>
        <Box mt="6" pt="6" borderTopWidth="1px">
          <Text fontSize="xs" color="fg.muted" textAlign="center">
            By creating an account, you agree to our <Text as="span" color="brand.500">Terms of Service</Text> and <Text as="span" color="brand.500">Privacy Policy</Text>
          </Text>
        </Box>
        <TrustIndicators />
      </Card.Body>
    </Card.Root>
  );
}