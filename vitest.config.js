import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    // apps/* ont leurs propres tests, lancés par `pnpm test:apps`.
    exclude: [".claude/**", "**/node_modules/**", "apps/**"],
  },
});
