# Shape → craft → reflect

Short loop so an agent can keep going after the product decisions in `docs/specs/` are settled.

## Shape

Write the work unit before editing code.

- Outcome in one sentence.
- Which spec section it touches.
- What will be true in the mock tests when it is done.
- What is explicitly out of scope.
- Branch name: `work/<unit-id>-<slug>`.

If the change needs a new Xiaomi endpoint that `mijiaAPI` does not expose, stop. Record that in the unit and do not invent the call.

## Craft

- Branch from `main`.
- Change the smallest set of files.
- Keep the in-process test double and the live backend behind the same HTTP API. Do not add a user-facing demo mode.
- Run `./scripts/smoke.sh`. If the web UI changed, also run `npm run build --prefix apps/web`.
- Commit on that branch. Message: `feat:`, `fix:`, `test:`, or `docs:` plus the unit id.

## Reflect

In the work unit, note:

- What the tests actually showed.
- Any live-only gap (camera model, ffmpeg missing, micam not present).
- Whether the spec needs a correction.

Do not mark a camera model "supported" because the mock stream played.
