# songbrain

**Song in, video plan out.** The official TypeScript/JavaScript client for the [Songbrain API](https://www.songbrain.ai/docs/api), the music analysis API for AI video.

One call returns the song DNA (genre, tempo, key, mood, instruments, loudness), a beat grid, sections, the best moments with reasons, word-timed lyrics, the story, world and palette, and a beat-synced shot plan with a ready prompt for every scene.

```bash
npm install songbrain
```

Node 18+. No runtime dependencies. ESM and CommonJS, with types.

## Quickstart

Get a key at [app.songbrain.ai/developers](https://app.songbrain.ai/developers). 5 songs a month are free.

```ts
import { Songbrain } from "songbrain";

const sb = new Songbrain(); // reads SONGBRAIN_API_KEY

const song = await sb.analyze({ file: "song.mp3" }); // or { audioUrl: "https://…/song.mp3" }

console.log(song.song_dna?.genre, song.song_dna?.tempo_bpm, song.song_dna?.key);
for (const s of song.shot_plan?.clip?.scenes ?? []) {
  console.log(`${s.start_sec.toFixed(2)}-${s.end_sec.toFixed(2)} [${s.act}] ${s.prompt}`);
}
```

`analyze()` uploads the song, waits until the analysis is done (typically 60–90 s) and resolves to the full document.

## Building blocks (API 2.0)

| What | Method | Price |
|---|---|---|
| Single tools: loudness, tempo and key, beat grid, best moments, timed lyrics, AI song detector | `runTools` | 1 to 5 credits each, about $0.02 to $0.10. 20 checks a month are free |
| Full song analysis | `analyze` | 10 or 25 credits, about $0.20 or $0.50. 5 songs a month are free |
| Film plan for your own video model | `createDirectorPlan` | 25 credits per clip, 50 per full song, about $0.50 or $1 |
| Finished video | `createVideo` | reel 500 credits ($10), music video 2,500 ($50), over 4 minutes 3,500 ($70) |

```ts
// one tool, or several on the same upload
const run = await sb.runTools({ tools: ["tempo-key", "beat-grid"], file: "song.mp3" });
console.log(run.results?.["tempo-key"]?.tempo_bpm);
const song = await sb.upgradeRun(run.id);           // the full analysis later, you only pay the difference

// wrong words in the transcription? Put them right before you make a video (free)
await sb.correctLyrics(song.id, lyrics);

// a film plan for your own image-to-video model
const plan = await sb.createDirectorPlan(song.id, { lengthSec: 30, look: "anime", clipLengths: [5, 10] });
for (const s of plan.plan?.scenes ?? []) console.log(s.start_sec, s.render_sec, s.start_image_prompt, s.video_prompt);

// or the finished film
const order = await sb.createVideo(song.id, { kind: "reel", look: "anime", maxCredits: 500, rightsConfirmed: true });
const video = await sb.getVideo(order.id);          // "processing" with a stage, then video.video.url
```

`createVideo` does not wait by default: a reel takes about 15 minutes, a music video 15 to 30, longer when others are waiting. Use a `webhookUrl` (`video.done` / `video.failed`) or ask again later. A copyright check runs before anything is charged, and if a video can't be made the credits come back. The scenes are filmed with Kling 4.5 (Preview). There is no Songbrain logo in the video; a title card at the start or the end is off unless you switch it on. On a test song a video is free and instant: an example film.

## Two modes

Every song is analysed in one of two modes. Use `dna` when you only need the data, or to sort many songs first. Then add the video direction to the ones you pick. `dna` plus the direction costs the same as `full`.

| Mode | What you get | Price |
|---|---|---|
| `dna` | Song DNA: `song_dna`, `timeline`, `best_moments`, `lyrics`, `scores`. No story, no shot plan | 10 credits, about $0.20 |
| `full` (default) | Song DNA + video direction: `story` and a beat-synced `shot_plan` with a prompt per scene | 25 credits, about $0.50 |
| Add direction later | `story` + `shot_plan` for a finished `dna` song. No new upload | 15 credits, about $0.30 |

```ts
let song = await sb.analyze({ file: "song.mp3", mode: "dna" }); // 10 credits: no story, no shot plan
if ((song.scores?.virality.score ?? 0) >= 80) {
  song = await sb.addDirection(song.id);                        // +15 credits, waits about 30-40 s
  console.log(song.shot_plan?.clip?.scenes[0]?.prompt);
}
```

The 5 free songs a month cover either mode. Adding the direction never uses a free song. If it fails, the 15 credits are refunded and the song stays `dna`. `GET /v1/songs/{id}/shot-plan` on a `dna` song answers 409 `no_direction`.

`addDirection(id, { wait: false })` resolves to the 202 body right away. `sb.example("sugar-rush", { mode: "dna" })` shows a `dna` document without a key.

CommonJS works too: `const { Songbrain } = require("songbrain");`

## Try it without a key

```ts
const sb = new Songbrain();
const { data } = await sb.examples();
const plan = await sb.exampleShotPlan("old-truck-home");
console.log(plan.shot_plan?.clip?.scenes[0]?.prompt);
```

## Methods

Every method resolves to the JSON body of the response. Field names are exactly the API's (snake_case). Types are exported: `Song`, `SongDNA`, `Timeline`, `BestMoment`, `Lyrics`, `Scores`, `Story`, `ShotPlan`, `Scene`, and more.

| Method | API call | Key |
|---|---|---|
| `analyze({ file?, audioUrl?, title?, artist?, webhookUrl?, externalRef?, filename?, lyrics?, mode?, test?, idempotencyKey?, wait = true, pollIntervalMs = 5000, timeoutMs = 300000 })` | `POST /songs`, then polls | yes |
| `addDirection(id, { wait = true, pollIntervalMs = 5000, timeoutMs = 300000 })` | `POST /songs/{id}/direction`, then polls | yes |
| `waitFor(id, { pollIntervalMs?, timeoutMs? })` | polls `GET /songs/{id}` | yes |
| `getSong(id, { view?, include? })` | `GET /songs/{id}` | yes |
| `shotPlan(id)` | `GET /songs/{id}/shot-plan` | yes |
| `listSongs({ limit = 20, startingAfter? })` | `GET /songs` (one page) | yes |
| `iterSongs({ pageSize = 100, startingAfter? })` | `GET /songs`, all pages (async iterator) | yes |
| `deleteSong(id)` | `DELETE /songs/{id}` | yes |
| `runTools({ tools, file?, audioUrl?, lyrics?, test?, wait = true, … })` | `POST /runs`, then polls `GET /runs/{id}` | yes |
| `getRun(id)` · `listRuns({ limit = 20, startingAfter? })` · `deleteRun(id)` | `/runs` | yes |
| `upgradeRun(id, { mode = "full", wait = true })` | `POST /runs/{id}/upgrade` | yes |
| `correctLyrics(songId, lyrics, { wait = true })` | `PUT /songs/{id}/lyrics` | yes |
| `createDirectorPlan(songId, { scope?, format?, lengthSec?, startSec?, look?, brief?, clipLengths?, wait = true, … })` | `POST /songs/{id}/director-plans` | yes |
| `getDirectorPlan(id)` · `listDirectorPlans(songId)` | `/director-plans/{id}` · `/songs/{id}/director-plans` | yes |
| `createVideo(songId, { maxCredits, rightsConfirmed, kind?, look?, story?, intro?, outro?, wait = false, … })` | `POST /songs/{id}/videos` | yes |
| `getVideo(id)` · `listVideos(songId)` | `/videos/{id}` · `/songs/{id}/videos` | yes |
| `account()` | `GET /account` | yes |
| `tools()` · `status()` | `GET /tools` · `GET /status` | no |
| `testWebhook(url)` | `POST /webhooks/test` | yes |
| `webhookDeliveries({ limit = 20 })` | `GET /webhooks/deliveries` | yes |
| `pricing()` | `GET /pricing` | no |
| `examples()` | `GET /examples` | no |
| `example(id, { view?, include?, mode? })` | `GET /examples/{id}` | no |
| `exampleShotPlan(id)` | `GET /examples/{id}/shot-plan` | no |

- `file` can be a path, a `Buffer`/`Uint8Array`, an `ArrayBuffer` or a `Blob`/`File`. MP3, WAV, FLAC, M4A, AAC, OGG or AIFF, up to 100 MB, 30 s to 10 min. The file name's extension has to match the audio; for bytes without a name the client detects the format or you pass `filename: "song.mp3"`.
- `wait: false` resolves to the 202 body right away: `{ id, status: "processing", eta_sec, billing }`.
- `view: "summary"` drops word timings and beat arrays (about 3x smaller). `include: ["song_dna", "shot_plan"]` returns only those sections.

```ts
new Songbrain({ apiKey: "sb_live_…", timeoutMs: 60_000, maxRetries: 3 });
```

Keep the key on your server. Never ship it in a browser or app bundle.

## Test mode

`analyze({ test: true })` is free, needs no audio and is done right away. It returns the Sugar Rush example analysis with your `title` and `externalRef`, `livemode: false` and `billing.type === "test"`. A `webhookUrl` still gets a signed `song.done`. Use it in CI:

```ts
const song = await sb.analyze({ test: true, title: "CI smoke test", externalRef: "build-123" });
assert(song.status === "done" && song.livemode === false);
```

## Idempotency

Every `analyze()` sends an `Idempotency-Key` (a random UUID) and reuses it when the client retries. So network errors, 5xx and 429 are retried for uploads too, and a retry never creates or charges a second song. Pass your own key to make retries across processes safe (same key within 24 h = same song):

```ts
await sb.analyze({ audioUrl: url, idempotencyKey: `order-${orderId}`, wait: false });
```

The same key with a different request throws a 409 `idempotency_key_reused`.

## Pagination

```ts
let page = await sb.listSongs({ limit: 50 });                  // { data, has_more, next_cursor }
page = await sb.listSongs({ limit: 50, startingAfter: page.next_cursor ?? undefined });

for await (const item of sb.iterSongs()) console.log(item.id, item.status, item.livemode);
```

## Rate limits and request ids

```ts
await sb.account();
console.log(sb.lastRateLimit); // { limit: 120, remaining: 119, reset: 0 }
console.log(sb.lastRequestId); // "req_…"
```

## User-Agent and coding agents

The SDK sends `User-Agent: songbrain-js/<version>`. When it runs inside a coding agent's shell (Claude Code, Cursor, Gemini CLI, Codex, opencode, Augment), it appends the agent's name, for example `songbrain-js/0.5.0 (agent: claude-code)`. The name comes from environment variables those tools set themselves (`AI_AGENT`, `CLAUDECODE`, `CURSOR_AGENT` …). Nothing else from your environment is sent. It tells us which agents developers build with. Set `SONGBRAIN_NO_AGENT_HINT=1` to turn it off.

## Errors

API errors throw `SongbrainError` with `status`, `code`, `message` and `requestId` (`req_…`; the message ends with `(request_id: req_…)`, quote it when you write to support). Subclasses: `AuthenticationError` (401), `InsufficientCredits` (402), `NotFound` (404), `RateLimited` (429, with `retryAfter` in seconds), `AnalysisFailed` (the song failed; credits are refunded; code `direction_failed` from `addDirection`) and `WaitTimeout` (the song keeps processing).

The client retries network errors, 429 and 5xx responses up to 3 times with backoff and honours `Retry-After` (up to 60 s). Song creation is retried too, because it carries an `Idempotency-Key`.

```ts
import { Songbrain, InsufficientCredits, RateLimited } from "songbrain";

try {
  await new Songbrain().analyze({ audioUrl: "https://example.com/song.mp3" });
} catch (e) {
  if (e instanceof InsufficientCredits) console.log("Top up at https://app.songbrain.ai/developers/billing");
  else if (e instanceof RateLimited) console.log("Try again in", e.retryAfter, "s");
  else throw e;
}
```

## Webhooks

Pass `webhookUrl` and Songbrain POSTs `song.done` or `song.failed` (and `account.low_balance`). `data.mode` says `full` or `dna`. After `addDirection` a second `song.done` arrives with its own event id and `data.direction_added: true`. Verify the `Songbrain-Signature` header against the raw body:

```ts
import express from "express";
import { verifyWebhook } from "songbrain";

app.post("/songbrain", express.raw({ type: "application/json" }), (req, res) => {
  if (!verifyWebhook(req.body, req.get("Songbrain-Signature"), process.env.SONGBRAIN_WEBHOOK_SECRET!)) {
    return res.sendStatus(400);
  }
  const event = JSON.parse(req.body.toString("utf8"));
  // event.id: "evt_…" (same on every retry), event.type: "song.done" | "song.failed" | "account.low_balance" | "ping"
  res.sendStatus(200);
});
```

`verifyWebhook(rawBody, header, secret, toleranceSec = 300)` returns a boolean. `constructWebhookEvent()` verifies and parses in one step.

Songbrain retries a failed delivery up to 10 times over about 3 days, with the same `event.id` every time. Store the ids you have handled and skip repeats. Check your receiver with a signed `ping`:

```ts
await sb.testWebhook("https://example.com/songbrain"); // { delivered, status_code, latency_ms, event_id }
await sb.webhookDeliveries({ limit: 20 });              // the last delivery attempts
```

## Prompts for video models

`best_moments` ranks the strongest windows of the song with the reason each one works. `shot_plan.clip` turns the top moment into a beat-cut edit of about 15 seconds, and every scene carries a ready prompt for an image or video model (Kling, Runway, Luma, Veo, fal, Replicate), written from one story, world and palette so the scenes belong together. `shot_plan.full_song` gives the cut points for a complete video.

## Coming from Spotify Audio Features?

New Spotify apps have had no access to `/audio-features` and `/audio-analysis` since November 27, 2024. `song_dna` carries tempo (`tempo_bpm`), key, energy and loudness (LUFS), `timeline` carries every beat, downbeat and section, for any audio file. Field-by-field mapping and a migration example: https://www.songbrain.ai/guides/spotify-audio-features-alternative

## Pricing

5 free songs per account per month, in either mode. Then 25 credits per `full` song (about $0.50) or 10 per `dna` song (about $0.20); adding the direction later costs 15 credits (about $0.30). No subscription. A `full` song includes everything: analysis, story and shot plan. Results are yours, also in a paid or white-label product. See [Terms §17](https://www.songbrain.ai/terms#api).

## Links

- API docs: https://www.songbrain.ai/docs/api
- OpenAPI: https://api.songbrain.ai/v1/openapi.json
- MCP server: https://api.songbrain.ai/v1/mcp
- Get a key: https://app.songbrain.ai/developers
- Source: https://github.com/songbrain-ai/songbrain

MIT License.
