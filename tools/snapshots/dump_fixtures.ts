/**
 * Prints the data exports of a frontend fixture file as one JSON object, for `tools/api_snapshot.py --compare`.
 * Runs with vite-node from `frontend/` (so `@/` and `?raw` imports resolve like in the tests):
 *   npx vite-node ../tools/snapshots/dump_fixtures.ts -- <absolute path of the fixture file>
 * Functions (`makeDevice`, ...) are left out; JSON.stringify drops them.
 */
const file = process.argv[process.argv.length - 1]
const mod: Record<string, unknown> = await import(/* @vite-ignore */ file)
process.stdout.write(JSON.stringify(mod))
