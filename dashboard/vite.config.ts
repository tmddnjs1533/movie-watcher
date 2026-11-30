import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vite";

/** 개발 서버에서 /status.json 요청을 ../data/status.json 으로 연결한다. */
function localStatus(): Plugin {
  return {
    name: "local-status",
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!req.url?.startsWith("/status.json")) return next();
        try {
          const body = readFileSync(resolve(__dirname, "../data/status.json"));
          res.setHeader("Content-Type", "application/json; charset=utf-8");
          res.end(body);
        } catch {
          res.statusCode = 404;
          res.end("data/status.json 이 없습니다. 먼저 python -m watcher.main 을 실행하세요.");
        }
      });
    },
  };
}

export default defineConfig({
  // GitHub Pages 의 하위 경로(/저장소이름/)에서도 동작하도록 상대 경로로 빌드
  base: "./",
  plugins: [react(), localStatus()],
});
