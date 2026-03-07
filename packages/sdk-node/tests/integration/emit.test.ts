/**
 * Integration test: Node SDK against running API (T058).
 * Requires: Docker stack up, TOKENTOLL_API_KEY, TOKENTOLL_TENANT_ID, valid customer_id.
 * Run: npm test -- --testPathPattern=integration
 */
import { TokenToll } from "../../src";

const baseUrl = process.env.TOKENTOLL_BASE_URL || "http://localhost:8000";
const apiKey = process.env.TOKENTOLL_API_KEY;
const tenantId = process.env.TOKENTOLL_TENANT_ID;
const customerId = process.env.TOKENTOLL_CUSTOMER_ID || "cust_test";

describe("TokenToll Node SDK integration", () => {
  const client = new TokenToll({
    apiKey: apiKey || "test-key",
    baseUrl,
    tenantId: tenantId || undefined,
  });

  it("emit sends usage event", async () => {
    if (!apiKey) {
      console.warn("TOKENTOLL_API_KEY not set, skipping emit test");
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
      console.warn("TOKENTOLL_API_KEY and TOKENTOLL_TENANT_ID required, skipping");
      return;
    }
    const balance = await client.getBalance(customerId);
    expect(balance).toHaveProperty("customer_id");
    expect(balance).toHaveProperty("usage");
    expect(balance).toHaveProperty("billing_cycle");
  });

  it("checkEntitlement returns allowed/remaining", async () => {
    if (!apiKey || !tenantId) {
      console.warn("TOKENTOLL_API_KEY and TOKENTOLL_TENANT_ID required, skipping");
      return;
    }
    const result = await client.checkEntitlement(customerId, "token_count", 1000);
    expect(result).toHaveProperty("allowed");
    expect(typeof result.allowed).toBe("boolean");
  });
});
