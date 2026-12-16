import { createServer } from "node:http";
import { loadConfig } from "./config.js";
import { createApp } from "./app.js";
import { resolveInvocationPath } from "./paths.js";

const configPath = resolveInvocationPath(process.env.ASSAY_GATEWAY_CONFIG ?? "gateway.yaml");
const config = await loadConfig(configPath);
createServer(createApp(config)).listen(config.port, () => {
  console.log(`Assay gateway listening on port ${config.port}`);
});
