import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv, type Plugin } from "vite";

export default defineConfig({ plugins: [react(), serverFunction()] });

/** Runs the function that Cloudflare runs online, so that `make app` has travel times too. It reads
 * the OneMap login from ../.env. Vite puts only names that start with VITE_ in the app's code. */
function serverFunction(): Plugin {
  return {
    name: "server-function",
    configureServer(server) {
      const env = loadEnv("", "..", "ONEMAP_");
      server.middlewares.use("/api/start", async (request, response, next) => {
        try {
          const parts: Buffer[] = [];
          for await (const part of request) parts.push(part);
          const { onRequestPost } = await server.ssrLoadModule("/functions/api/start.ts");
          const asked = new Request("http://localhost/api/start", { method: "POST", body: Buffer.concat(parts) });
          const answer: Response = await onRequestPost({ request: asked, env });
          response.writeHead(answer.status, { "Content-Type": "application/json" });
          response.end(await answer.text());
        } catch (error) {
          next(error);
        }
      });
    },
  };
}
