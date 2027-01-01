/* Runs the page tests: npm test, or npm test -- src/App.test.tsx for one file.
   Windows accepts both c:\ and C:\ for the same folder, and an editor may open the project either way. Vitest takes
   the two spellings for two copies of itself, and then no test is found. So go to the real spelling first. */
import { spawnSync } from "node:child_process"
import { realpathSync } from "node:fs"
import { dirname, join } from "node:path"
import { fileURLToPath } from "node:url"

const real = realpathSync.native(dirname(fileURLToPath(import.meta.url)))
const here = real[0].toUpperCase() + real.slice(1)
const done = spawnSync(process.execPath, [join(here, "node_modules/vitest/vitest.mjs"), "run", ...process.argv.slice(2)], { cwd: here, stdio: "inherit" })
process.exit(done.status ?? 1)
