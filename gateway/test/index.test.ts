import { expect, it } from "vitest";

import { gatewayLayer } from "../src/index.js";

it("loads the gateway workspace", () => {
  expect(gatewayLayer).toBe("gateway");
});
