import type { AddressInfo } from "node:net";
import { afterEach, describe, expect, it } from "vitest";
import { createAppServer } from "../src/server.js";

describe("health and readiness probes", () => {
  const servers: ReturnType<typeof createAppServer>[] = [];

  afterEach(async () => {
    delete process.env.EXAMPLE_NODE_SECRET;
    await Promise.all(
      servers.splice(0).map((s) => new Promise<void>((resolve) => s.close(() => resolve()))),
    );
  });

  async function boot(required: readonly string[] = []): Promise<string> {
    const server = createAppServer(required);
    servers.push(server);
    await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
    const { port } = server.address() as AddressInfo;
    return `http://127.0.0.1:${port}`;
  }

  it("returns 200 on /healthz", async () => {
    const base = await boot();
    const res = await fetch(`${base}/healthz`);
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ status: "ok" });
  });

  it("checks secret presence without exposing values on /readyz", async () => {
    const base = await boot(["EXAMPLE_NODE_SECRET"]);
    const unready = await fetch(`${base}/readyz`);
    expect(unready.status).toBe(503);
    expect(await unready.json()).toEqual({
      status: "not_ready",
      missing: ["EXAMPLE_NODE_SECRET"],
    });

    process.env.EXAMPLE_NODE_SECRET = "present-placeholder";
    const ready = await fetch(`${base}/readyz`);
    const text = await ready.text();
    expect(ready.status).toBe(200);
    expect(JSON.parse(text)).toEqual({ status: "ready" });
    expect(text).not.toContain("present-placeholder");
  });
});
