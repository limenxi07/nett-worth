import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv, type Plugin } from "vite";

export default defineConfig({ plugins: [react(), serverFunctions()] });

/** Runs the functions that Cloudflare runs online, so that `make app` has travel times too. It reads
 * the OneMap login from ../.env. Vite puts only names that start with VITE_ in the app's code.
 * Reports always answer "not set up yet" here, so that trying the form never opens a real issue. */
function serverFunctions(): Plugin {
  return {
    name: "server-functions",
    configureServer(server) {
      const env = loadEnv("", "..", "ONEMAP_");
      for (const path of ["/api/start", "/api/report"]) {
        server.middlewares.use(path, async (request, response, next) => {
          try {
            const parts: Buffer[] = [];
            for await (const part of request) parts.push(part);
            const { onRequestPost } = await server.ssrLoadModule(`/functions${path}.ts`);
            const asked = new Request(`http://${request.headers.host}${path}`, {
              method: "POST",
              headers: { Origin: request.headers.origin ?? "" },
              body: Buffer.concat(parts),
            });
            const answer: Response = await onRequestPost({ request: asked, env });
            response.writeHead(answer.status, { "Content-Type": "application/json" });
            response.end(await answer.text());
          } catch (error) {
            next(error);
          }
        });
      }
    },
  };
}
