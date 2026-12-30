import type { AddressInfo } from "node:net";
import { performance } from "node:perf_hooks";
import { describe, expect, it } from "vitest";
import { createAppServer } from "../src/server.js";

const P95_BUDGET_MS = 25;

describe("non-functional latency budget", () => {
  it("serves /healthz under p95 budget", async () => {
    const server = createAppServer();
    await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
    const { port } = server.address() as AddressInfo;
    const url = `http://127.0.0.1:${port}/healthz`;

    await fetch(url);
    const samples: number[] = [];
    for (let i = 0; i < 40; i += 1) {
      const start = performance.now();
      const res = await fetch(url);
      samples.push(performance.now() - start);
      expect(res.status).toBe(200);
    }
    await new Promise<void>((resolve) => server.close(() => resolve()));

    samples.sort((a, b) => a - b);
    const p95 = samples[Math.floor(samples.length * 0.95) - 1];
    expect(p95).toBeLessThanOrEqual(P95_BUDGET_MS);
  });
});
