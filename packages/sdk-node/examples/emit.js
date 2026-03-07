/**
 * 3-line emit example (FR-025).
 * Set TOKENTOLL_API_KEY in env.
 */
const { TokenToll } = require("@tokentoll/sdk-node");

const client = new TokenToll({ apiKey: process.env.TOKENTOLL_API_KEY });
client.emit("cust_xxx", "token_count", 1500).then(console.log);
