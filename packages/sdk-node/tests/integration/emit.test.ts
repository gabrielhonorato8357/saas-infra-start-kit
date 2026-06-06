/**
 * Integration test: Node SDK against running API (T058).
 * Requires: Docker stack up, METERSTACK_API_KEY, METERSTACK_TENANT_ID, valid customer_id.
 * Run: npm test -- --testPathPattern=integration
 */
import { MeterStack } from "../../src";

const baseUrl = process.env.METERSTACK_BASE_URL || "http://localhost:8000";
const apiKey = process.env.METERSTACK_API_KEY;
const tenantId = process.env.METERSTACK_TENANT_ID;
const customerId = process.env.METERSTACK_CUSTOMER_ID || "cust_test";

describe("MeterStack Node SDK integration", () => {
  const client = new MeterStack({
    apiKey: apiKey || "test-key",
    baseUrl,
    tenantId: tenantId || undefined,
  });

  it("emit sends usage event", async () => {
    if (!apiKey) {
      console.warn("METERSTACK_API_KEY not set, skipping emit test");
      return;
    }
    const result = await client.emit(customerId, "token_count", 100);
    expect(result.accepted).toBeDefined();
    expect(result.rejected).toBeDefined();
    expect(typeof result.accepted).toBe("number");
    expect(typeof result.rejected).toBe("number");
  });

  it("getBalance returns balance when tenant and customer exist", async () => {
    if (!apiKey || !tenantId) {
      console.warn("METERSTACK_API_KEY and METERSTACK_TENANT_ID required, skipping");
      return;
    }
    const balance = await client.getBalance(customerId);
    expect(balance).toHaveProperty("customer_id");
    expect(balance).toHaveProperty("usage");
    expect(balance).toHaveProperty("billing_cycle");
  });

  it("checkEntitlement returns allowed/remaining", async () => {
    if (!apiKey || !tenantId) {
      console.warn("METERSTACK_API_KEY and METERSTACK_TENANT_ID required, skipping");
      return;
    }
    const result = await client.checkEntitlement(customerId, "token_count", 1000);
    expect(result).toHaveProperty("allowed");
    expect(typeof result.allowed).toBe("boolean");
  });
});
