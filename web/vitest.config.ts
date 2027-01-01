import { mergeConfig } from "vite"
import { defineConfig } from "vitest/config"
import lab from "./vite.config"

export default mergeConfig(lab, defineConfig({ test: { setupFiles: ["./src/strict.ts"] } }))
