import type { AddressInfo } from "node:net";
import { describe, expect, it } from "vitest";
import { createAppServer } from "../src/server.js";

describe("server boot and route integration", () => {
  it("boots, serves probes, returns 404 on unknown paths, and closes cleanly", async () => {
    const server = createAppServer();
    await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
    const { port } = server.address() as AddressInfo;
    const base = `http://127.0.0.1:${port}`;

    expect((await fetch(`${base}/healthz`)).status).toBe(200);
    expect((await fetch(`${base}/readyz`)).status).toBe(200);
    expect((await fetch(`${base}/unknown`)).status).toBe(404);

    await new Promise<void>((resolve) => server.close(() => resolve()));
  });
});
