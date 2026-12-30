import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { fileURLToPath } from "node:url";

export function missingSecrets(requiredNames: readonly string[]): string[] {
  return requiredNames.filter((name) => !process.env[name]);
}

function sendJson(res: ServerResponse, statusCode: number, payload: unknown): void {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    "content-type": "application/json",
    "content-length": Buffer.byteLength(body),
  });
  res.end(body);
}

export function createAppServer(requiredSecrets: readonly string[] = []): Server {
  return createServer((req: IncomingMessage, res: ServerResponse) => {
    if (req.method === "GET" && req.url === "/healthz") {
      sendJson(res, 200, { status: "ok" });
      return;
    }
    if (req.method === "GET" && req.url === "/readyz") {
      const missing = missingSecrets(requiredSecrets);
      if (missing.length > 0) {
        sendJson(res, 503, { status: "not_ready", missing });
        return;
      }
      sendJson(res, 200, { status: "ready" });
      return;
    }
    sendJson(res, 404, { status: "not_found" });
  });
}

export function startServer(port = Number(process.env.NODE_PORT ?? 3000)): Server {
  const server = createAppServer();
  server.listen(port);
  const shutdown = (): void => {
    server.close(() => {
      process.exit(0);
    });
  };
  process.on("SIGTERM", shutdown);
  process.on("SIGINT", shutdown);
  return server;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  startServer();
}
