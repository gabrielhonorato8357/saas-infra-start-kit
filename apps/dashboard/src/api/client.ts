/** API client for MeterStack backend. */

const getHeaders = (apiKey: string): HeadersInit => ({
  "Content-Type": "application/json",
  Authorization: `Bearer ${apiKey}`,
});

export async function apiFetch<T>(
  baseUrl: string,
  apiKey: string,
  path: string,
  init?: RequestInit
): Promise<T> {
  const url = `${baseUrl.replace(/\/$/, "")}${path.startsWith("/") ? path : `/${path}`}`;
  const res = await fetch(url, {
    ...init,
    headers: {
      ...getHeaders(apiKey),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ message: res.statusText }));
    throw new Error((err as { message?: string }).message || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export async function getAnalytics(baseUrl: string, apiKey: string) {
  return apiFetch<{
    tenants: number;
    customers: number;
    invoices_total: number;
    invoices_synced: number;
    invoices_failed: number;
    usage_events_24h: number;
  }>(baseUrl, apiKey, "/analytics");
}

export async function reloadConfig(baseUrl: string, apiKey: string) {
  return apiFetch<{
    reloaded: boolean;
    plans_synced: number;
    meters_synced: number;
  }>(baseUrl, apiKey, "/config/reload", { method: "POST" });
}

export async function listTenants(baseUrl: string, apiKey: string) {
  return apiFetch<{ id: string; name: string; slug: string }[]>(
    baseUrl,
    apiKey,
    "/tenants"
  );
}

export async function listPlans(baseUrl: string, apiKey: string, tenantId: string) {
  return apiFetch<{ id: string; name: string; pricing_model: string; provider?: string }[]>(
    baseUrl,
    apiKey,
    `/tenants/${tenantId}/plans`
  );
}

export async function listCustomers(
  baseUrl: string,
  apiKey: string,
  tenantId: string
) {
  return apiFetch<
    { id: string; tenant_id: string; plan_id: string; external_id: string; name?: string }[]
  >(baseUrl, apiKey, `/tenants/${tenantId}/customers`);
}

export async function getBalance(
  baseUrl: string,
  apiKey: string,
  tenantId: string,
  customerId: string
) {
  return apiFetch<{
    customer_id: string;
    credit_balance: number;
    usage: Record<string, number>;
    billing_cycle: { start: string; end: string };
    estimated_cost?: number;
  }>(baseUrl, apiKey, `/tenants/${tenantId}/customers/${customerId}/balance`);
}

export async function addCredits(
  baseUrl: string,
  apiKey: string,
  tenantId: string,
  customerId: string,
  amount: number
) {
  return apiFetch<{
    customer_id: string;
    credit_balance: number;
    amount_added: number;
  }>(baseUrl, apiKey, `/tenants/${tenantId}/customers/${customerId}/credits`, {
    method: "POST",
    body: JSON.stringify({ amount }),
  });
}

export async function listConfigPlans(baseUrl: string, apiKey: string) {
  return apiFetch<{ id: string; name: string }[]>(
    baseUrl,
    apiKey,
    "/config/plans"
  );
}

export async function getConfigPlan(
  baseUrl: string,
  apiKey: string,
  planId: string
) {
  return apiFetch<{
    id: string;
    name: string;
    pricing_model: string;
    provider?: string;
    meters?: Record<string, unknown>;
    pricing_config?: Record<string, unknown>;
    entitlements?: Record<string, { hard_limit?: number; soft_limit?: number }>;
    free_tier?: Record<string, number>;
  }>(baseUrl, apiKey, `/config/plans/${planId}`);
}

export type PlanConfigBody = {
  name: string;
  pricing_model: string;
  provider?: string;
  meters?: Record<string, unknown>;
  pricing_config?: Record<string, unknown>;
  entitlements?: Record<string, { hard_limit?: number; soft_limit?: number }>;
  free_tier?: Record<string, number>;
};

export async function saveConfigPlan(
  baseUrl: string,
  apiKey: string,
  planId: string,
  body: PlanConfigBody
) {
  return apiFetch<PlanConfigBody & { id: string }>(
    baseUrl,
    apiKey,
    `/config/plans/${planId}`,
    { method: "PUT", body: JSON.stringify(body) }
  );
}

export async function deleteConfigPlan(
  baseUrl: string,
  apiKey: string,
  planId: string
) {
  return apiFetch<{ deleted: string }>(
    baseUrl,
    apiKey,
    `/config/plans/${planId}`,
    { method: "DELETE" }
  );
}

export async function listInvoices(
  baseUrl: string,
  apiKey: string,
  tenantId: string,
  customerId: string
) {
  return apiFetch<
    {
      id: string;
      status: string;
      subtotal: number;
      amount_due: number;
      period_start: string;
      period_end: string;
    }[]
  >(baseUrl, apiKey, `/tenants/${tenantId}/customers/${customerId}/invoices`);
}
