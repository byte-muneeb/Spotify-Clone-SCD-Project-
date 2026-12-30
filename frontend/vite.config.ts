import { accessSync, constants } from "node:fs";
import { resolve } from "node:path";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

function resolveEnvDir(): string {
  try {
    accessSync(resolve(__dirname, "..", ".env"), constants.R_OK);
    return "..";
  } catch {
    return ".";
  }
}

export default defineConfig({
  envDir: resolveEnvDir(),
  plugins: [react()],
  server: {
    port: 5173,
  },
});
