/**
 * MeterStack Node.js SDK — emit usage, get balance, check entitlements.
 * FR-025, FR-026, FR-027: 3-line emit, sensible defaults.
 */

export interface MeterStackConfig {
  apiKey: string;
  baseUrl?: string;
  tenantId?: string;
}

export interface BalanceResponse {
  customer_id: string;
  credit_balance: number;
  usage: Record<string, number>;
  billing_cycle: { start: string; end: string };
  estimated_cost?: number;
}

export interface CheckEntitlementResponse {
  allowed: boolean;
  remaining?: number;
  reason?: string;
}

export class MeterStack {
  private readonly apiKey: string;
  private readonly baseUrl: string;
  private readonly tenantId: string | undefined;

  constructor(config: MeterStackConfig) {
    this.apiKey = config.apiKey;
    this.baseUrl = (config.baseUrl ?? process.env.METERSTACK_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");
    this.tenantId = config.tenantId ?? process.env.METERSTACK_TENANT_ID;
  }

  /**
   * Emit a usage event. Idempotent via generated event_id.
   * @example
   * const client = new MeterStack({ apiKey: process.env.METERSTACK_API_KEY });
   * await client.emit('cust_xxx', 'token_count', 1500);
   */
  async emit(
    customerId: string,
    meterName: string,
    quantity: number,
    metadata?: Record<string, unknown>
  ): Promise<{ accepted: number; rejected: number }> {
    const eventId = `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`;
    const timestamp = new Date().toISOString();
    const body = {
      event_id: eventId,
      customer_id: customerId,
      meter_name: meterName,
      quantity,
      timestamp,
      metadata: metadata ?? undefined,
    };
    const res = await fetch(`${this.baseUrl}/v1/events`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${this.apiKey}`,
      },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const err = (await res.json().catch(() => ({}))) as { error?: { message?: string } };
      throw new Error(err?.error?.message ?? `MeterStack API error: ${res.status}`);
    }
    const data = (await res.json()) as { accepted: number; rejected: number };
    return { accepted: data.accepted, rejected: data.rejected };
  }

  /**
   * Get customer balance (credits, usage per meter, billing cycle).
   * tenantId from config or pass as second arg.
   */
  async getBalance(customerId: string, tenantId?: string): Promise<BalanceResponse> {
    const tenant = tenantId ?? this.tenantId;
    if (!tenant) throw new Error("tenantId required (set in config or pass as second arg)");
    const res = await fetch(`${this.baseUrl}/v1/tenants/${tenant}/customers/${customerId}/balance`, {
      headers: {
        Authorization: `Bearer ${this.apiKey}`,
      },
    });
    if (!res.ok) {
      const err = (await res.json().catch(() => ({}))) as { error?: { message?: string } };
      throw new Error(err?.error?.message ?? `MeterStack API error: ${res.status}`);
    }
    return res.json() as Promise<BalanceResponse>;
  }

  /**
   * Check if customer can consume quantity on meter (hard limit).
   * tenantId from config or pass as fourth arg.
   */
  async checkEntitlement(
    customerId: string,
    meterName: string,
    quantity: number,
    tenantId?: string
  ): Promise<CheckEntitlementResponse> {
    const tenant = tenantId ?? this.tenantId;
    if (!tenant) throw new Error("tenantId required (set in config or pass as fourth arg)");
    const res = await fetch(
      `${this.baseUrl}/v1/tenants/${tenant}/customers/${customerId}/check-entitlement`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${this.apiKey}`,
        },
        body: JSON.stringify({ meter_name: meterName, quantity }),
      }
    );
    if (!res.ok) {
      const err = (await res.json().catch(() => ({}))) as { error?: { message?: string } };
      throw new Error(err?.error?.message ?? `MeterStack API error: ${res.status}`);
    }
    return res.json() as Promise<CheckEntitlementResponse>;
  }
}
