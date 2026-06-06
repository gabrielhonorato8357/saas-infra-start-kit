/**
 * 3-line emit example (FR-025).
 * Set METERSTACK_API_KEY in env.
 */
const { MeterStack } = require("@meterstack/sdk-node");

const client = new MeterStack({ apiKey: process.env.METERSTACK_API_KEY });
client.emit("cust_xxx", "token_count", 1500).then(console.log);
