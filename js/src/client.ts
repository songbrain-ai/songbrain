import {
  AnalysisFailed,
  AuthenticationError,
  InsufficientCredits,
  NotFound,
  RateLimited,
  SongbrainError,
  WaitTimeout,
} from "./errors.js";
import type {
  Account,
  DeleteResult,
  DirectionCreated,
  DirectorPlan,
  DirectorPlanList,
  ExampleList,
  LyricsUpdate,
  Mode,
  Pricing,
  RateLimitInfo,
  Run,
  RunList,
  SectionName,
  Song,
  SongCreated,
  SongList,
  SongListItem,
  SongShotPlan,
  ToolId,
  ToolList,
  Video,
  VideoList,
  WebhookDeliveryList,
  WebhookTestResult,
} from "./types.js";
import { userAgent } from "./agent.js";

export const DEFAULT_BASE_URL = "https://api.songbrain.ai/v1";
const REQUEST_ID_HEADER = "Songbrain-Request-Id";
const IDEMPOTENCY_HEADER = "Idempotency-Key";

/** A Blob/File, a Buffer or bytes, or a local file path (Node). */
export type FileInput = Blob | Uint8Array | ArrayBuffer | string;

export interface SongbrainOptions {
  /** Your key (`sb_live_…`). Defaults to `process.env.SONGBRAIN_API_KEY`. The example endpoints work without a key. */
  apiKey?: string;
  /** Defaults to `process.env.SONGBRAIN_BASE_URL` or https://api.songbrain.ai/v1. */
  baseUrl?: string;
  /** Timeout for each HTTP request in ms (uploads included). Default 60 000. */
  timeoutMs?: number;
  /**
   * How often to retry network errors, 429 and 5xx responses, with backoff. Default 3.
   * Song creation is retried too, because every create sends an `Idempotency-Key`.
   */
  maxRetries?: number;
  /** A custom fetch implementation. Defaults to the global fetch. */
  fetch?: typeof fetch;
}

export interface AnalyzeOptions {
  /** A Blob/File, a Buffer or bytes, or a local file path. Pass this or `audioUrl`. */
  file?: FileInput;
  /** A public http(s) URL of the audio file. Pass this or `file`. */
  audioUrl?: string;
  title?: string;
  artist?: string;
  /** Receives `song.done` / `song.failed`. */
  webhookUrl?: string;
  /** Your own id, echoed back in responses and webhooks. */
  externalRef?: string;
  /** File name for an upload. Its extension must match the audio format. Taken from the path or File name, or guessed from the bytes. */
  filename?: string;
  /**
   * The song's lyrics as plain text (up to 20,000 characters), e.g. from Suno. The
   * analysis then uses your exact words on the transcription's timing
   * (`lyrics.source` = "provided_lyrics"); words the singer can't be heard on are
   * left out, never guessed.
   */
  lyrics?: string;
  /**
   * "full" (the API default, 25 credits) = Song DNA + video direction (story, shot plan).
   * "dna" (10 credits) = Song DNA only: song_dna, timeline, best_moments, lyrics and
   * scores, no story and no shot plan. Add the direction later with `addDirection`
   * (15 credits). Left out, nothing is sent and the API uses "full". A free song covers either mode.
   */
  mode?: Mode;
  /**
   * Test mode: free, never charged, no audio needed. The song is done right away and
   * returns the Sugar Rush example analysis with `livemode: false`. `song.done` is
   * still sent to `webhookUrl`. Made for CI and integration tests.
   */
  test?: boolean;
  /**
   * Sent as `Idempotency-Key`. By default a random UUID per call, reused across the
   * client's own retries, so a retried create never makes a second song. Pass your
   * own (e.g. your job id) to make retries across processes safe too (24 h window).
   */
  idempotencyKey?: string;
  /** Wait until the song is done and return the full document (default true). */
  wait?: boolean;
  /** Time between status checks while waiting. Default 5 000. */
  pollIntervalMs?: number;
  /** Total time to wait before throwing `WaitTimeout`. Default 300 000. */
  timeoutMs?: number;
}

export interface WaitOptions {
  pollIntervalMs?: number;
  timeoutMs?: number;
}

export interface ListSongsOptions {
  /** Page size, 1-100. Default 20. */
  limit?: number;
  /** A song id, usually the previous page's `next_cursor`. Returns the songs after it. */
  startingAfter?: string;
}

export interface IterSongsOptions {
  /** Songs per request, 1-100. Default 100. */
  pageSize?: number;
  /** Start after this song id. */
  startingAfter?: string;
}

export interface GetSongOptions {
  /** "summary" drops word timings and beat arrays (about 3x smaller). */
  view?: "full" | "summary";
  /** Only these sections, e.g. ["song_dna", "shot_plan"]. */
  include?: SectionName[] | string;
}

export interface ExampleOptions extends GetSongOptions {
  /** "dna" returns what a Song DNA-only song looks like: no story, no shot plan, a `direction` offer. */
  mode?: Mode;
}

export interface AddDirectionOptions extends WaitOptions {
  /** Wait until the direction is there and return the full document (default true). */
  wait?: boolean;
}

export interface RunToolsOptions extends WaitOptions {
  /** One tool id or several. See `tools()` for prices. */
  tools: (ToolId | (string & {})) | (ToolId | (string & {}))[];
  /** A Blob/File, a Buffer or bytes, or a local file path. Pass this or `audioUrl`. */
  file?: FileInput;
  audioUrl?: string;
  title?: string;
  /** Your exact words, for the `lyrics` tool. */
  lyrics?: string;
  /** Receives `run.done` / `run.failed`. */
  webhookUrl?: string;
  externalRef?: string;
  filename?: string;
  /** Instant sample answer, never charged. No audio needed. */
  test?: boolean;
  idempotencyKey?: string;
  /** Wait until the run is done (default true). */
  wait?: boolean;
}

export interface UpgradeRunOptions extends WaitOptions {
  /** Default "full". */
  mode?: Mode;
  /** Wait until the song is done and return the full document (default true). */
  wait?: boolean;
}

export interface CorrectLyricsOptions extends WaitOptions {
  /** Wait until the words are placed and return the song with its `lyrics` (default true). */
  wait?: boolean;
}

export interface DirectorPlanOptions extends WaitOptions {
  /** "clip" (default, 25 credits) or "full_song" (50 credits). */
  scope?: "clip" | "full_song";
  /** Default 9:16 for a clip, 16:9 for a full song. */
  format?: string;
  /** Clip only, 15 to 60. Default 45. */
  lengthSec?: number;
  /** Clip only. Default: around the best moment. */
  startSec?: number;
  /** "live_action" (default), "anime" or your own words. */
  look?: string;
  /** What you want to see, up to 1,500 characters. */
  brief?: string;
  /** The seconds your video model can render. Default [5, 10]. Sets every `render_sec`. */
  clipLengths?: number[];
  webhookUrl?: string;
  idempotencyKey?: string;
  /** Wait until the plan is written (default true). */
  wait?: boolean;
}

export interface CreateVideoOptions extends WaitOptions {
  /** The most you want to pay. Reel 500 credits, music video 2,500, over 4 minutes 3,500. */
  maxCredits: number;
  /** Must be true: you hold the rights to use this song in a video. */
  rightsConfirmed: boolean;
  /** "reel" (default): 9:16, about 45 seconds. "music_video": the whole song in 16:9. */
  kind?: "reel" | "music_video";
  look?: "live_action" | "anime";
  model?: string;
  /** Your own idea, up to 600 characters. Leave it out and Songbrain finds one. */
  story?: string;
  /** A card with the song's title and artist as you sent them. Off by default. */
  intro?: boolean;
  outro?: boolean;
  /** Receives `video.done` / `video.failed`. */
  webhookUrl?: string;
  idempotencyKey?: string;
  /** Wait until the film is finished. Default false: it takes 15 to 30 minutes, longer when others are waiting. */
  wait?: boolean;
}

type Json = Record<string, unknown>;

const MAX_RETRY_WAIT_SEC = 60;
const MIME: Record<string, string> = {
  mp3: "audio/mpeg",
  wav: "audio/wav",
  flac: "audio/flac",
  ogg: "audio/ogg",
  m4a: "audio/mp4",
  aac: "audio/aac",
  aiff: "audio/aiff",
  aif: "audio/aiff",
};

function env(name: string): string | undefined {
  const p = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process;
  return p?.env?.[name] || undefined;
}

/** Guess the audio format from the first bytes (the API checks the extension against the contents). */
export function sniffExtension(head: Uint8Array): string | null {
  const ascii = (from: number, to: number) => String.fromCharCode(...head.subarray(from, to));
  if (ascii(0, 3) === "ID3") return "mp3";
  if (ascii(0, 4) === "RIFF" && ascii(8, 12) === "WAVE") return "wav";
  if (ascii(0, 4) === "fLaC") return "flac";
  if (ascii(0, 4) === "OggS") return "ogg";
  if (ascii(0, 4) === "FORM" && ["AIFF", "AIFC"].includes(ascii(8, 12))) return "aiff";
  if (ascii(4, 8) === "ftyp") return "m4a";
  const b0 = head[0];
  const b1 = head[1];
  if (b0 === 0xff && b1 !== undefined && (b1 & 0xe0) === 0xe0) return (b1 & 0x06) === 0 ? "aac" : "mp3";
  return null;
}

function extOf(name: string): string {
  const base = name.split(/[\\/]/).pop() ?? "";
  const i = base.lastIndexOf(".");
  return i > 0 ? base.slice(i + 1).toLowerCase() : "";
}

function baseName(name: string): string {
  return name.split(/[\\/]/).pop() ?? name;
}

function retryAfterSeconds(value: string | null): number | null {
  if (!value) return null;
  const n = Number(value);
  if (Number.isFinite(n)) return Math.max(0, n);
  const when = Date.parse(value);
  return Number.isNaN(when) ? null : Math.max(0, (when - Date.now()) / 1000);
}

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

function intHeader(value: string | null): number | null {
  if (value === null || value === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? Math.trunc(n) : null;
}

function rateLimitFrom(headers: Headers): RateLimitInfo | null {
  const limit = intHeader(headers.get("X-RateLimit-Limit"));
  if (limit === null) return null;
  return {
    limit,
    remaining: intHeader(headers.get("X-RateLimit-Remaining")),
    reset: intHeader(headers.get("X-RateLimit-Reset")),
  };
}

/** A random UUID v4: Web Crypto where available (browsers, Node 19+), node:crypto on Node 18. */
async function newIdempotencyKey(): Promise<string> {
  const c = (globalThis as { crypto?: { randomUUID?: () => string } }).crypto;
  if (typeof c?.randomUUID === "function") return c.randomUUID();
  try {
    const { randomUUID } = await import("node:crypto");
    return randomUUID();
  } catch {
    const hex = Array.from({ length: 32 }, () => Math.floor(Math.random() * 16).toString(16));
    hex[12] = "4";
    hex[16] = ((parseInt(hex[16] as string, 16) & 0x3) | 0x8).toString(16);
    const h = hex.join("");
    return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
  }
}

/**
 * Client for the Songbrain API. Every method resolves to the JSON body of
 * the response.
 *
 * ```ts
 * const sb = new Songbrain(); // reads SONGBRAIN_API_KEY
 * const song = await sb.analyze({ file: "song.mp3" });
 * for (const s of song.shot_plan?.clip?.scenes ?? []) console.log(s.start_sec, s.prompt);
 * ```
 */
export class Songbrain {
  readonly apiKey: string | undefined;
  readonly baseUrl: string;
  readonly timeoutMs: number;
  readonly maxRetries: number;
  private readonly fetchImpl: typeof fetch;
  /**
   * `{ limit, remaining, reset }` from the `X-RateLimit-*` headers of the last response
   * that had them (null before that). `reset` is seconds until the window has room.
   */
  lastRateLimit: RateLimitInfo | null = null;
  /** The `Songbrain-Request-Id` of the last response (null before the first one). */
  lastRequestId: string | null = null;
  /** @internal Overridable in tests. */
  _sleep: (ms: number) => Promise<void> = sleep;

  constructor(options: SongbrainOptions = {}) {
    this.apiKey = options.apiKey !== undefined ? options.apiKey || undefined : env("SONGBRAIN_API_KEY");
    this.baseUrl = (options.baseUrl ?? env("SONGBRAIN_BASE_URL") ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.timeoutMs = options.timeoutMs ?? 60_000;
    this.maxRetries = Math.max(0, options.maxRetries ?? 3);
    const f = options.fetch ?? (globalThis.fetch as typeof fetch | undefined);
    if (!f) throw new Error("No global fetch found. Use Node 18+ or pass `fetch` in the options.");
    this.fetchImpl = f;
  }

  // ── songs ────────────────────────────────────────────────────────────────

  /**
   * Analyse a song from a file or a public URL. Pass exactly one of `file` or `audioUrl`
   * (or neither with `test: true`).
   * Typically 60-90 s. With `wait: true` (default) resolves to the full document;
   * with `wait: false` to the 202 body `{ id, status: "processing", eta_sec, billing }`.
   */
  analyze(options: AnalyzeOptions & { wait: false }): Promise<SongCreated>;
  analyze(options: AnalyzeOptions & { wait?: true }): Promise<Song>;
  analyze(options: AnalyzeOptions): Promise<Song | SongCreated>;
  async analyze(options: AnalyzeOptions): Promise<Song | SongCreated> {
    const created = await this.create<SongCreated>("/songs", options, {
      title: options.title,
      artist: options.artist,
      webhook_url: options.webhookUrl,
      external_ref: options.externalRef,
      lyrics: options.lyrics,
      mode: options.mode,
    });
    if (options.wait === false) return created;
    return this.waitFor(created.id, {
      pollIntervalMs: options.pollIntervalMs,
      timeoutMs: options.timeoutMs,
    });
  }

  /** Poll GET /songs/{id} until the song is done. Throws `AnalysisFailed` or `WaitTimeout`. */
  waitFor(songId: string, options: WaitOptions = {}): Promise<Song> {
    return this.poll(songId, options, false);
  }

  /**
   * Add the video direction (story + shot plan) to a finished `mode: "dna"` song:
   * `POST /songs/{id}/direction`. 15 credits (never a free song), refunded automatically
   * if it fails. No new upload. Takes about 30-40 s; the song is "processing" meanwhile,
   * then "done" again with `mode: "full"`. Test-mode songs (`test_…`) upgrade right away, for free.
   *
   * With `wait: true` (default) resolves to the full document; with `wait: false` to the
   * 202 body `{ id, status: "processing", mode: "full", eta_sec, billing }`.
   * Throws `AnalysisFailed` (code "direction_failed", credits refunded, the song stays "dna"),
   * `InsufficientCredits` (402), or `SongbrainError` 409 `direction_included`, `not_done`,
   * `song_failed`, `direction_in_progress`.
   */
  addDirection(songId: string, options: AddDirectionOptions & { wait: false }): Promise<DirectionCreated>;
  addDirection(songId: string, options?: AddDirectionOptions & { wait?: true }): Promise<Song>;
  addDirection(songId: string, options?: AddDirectionOptions): Promise<Song | DirectionCreated>;
  async addDirection(songId: string, options: AddDirectionOptions = {}): Promise<Song | DirectionCreated> {
    const created = await this.request<DirectionCreated>("POST", `/songs/${encodeURIComponent(songId)}/direction`);
    if (options.wait === false) return created;
    return this.poll(songId, options, true);
  }

  private async poll(songId: string, options: WaitOptions, direction: boolean): Promise<Song> {
    const timeoutMs = options.timeoutMs ?? 300_000;
    const interval = Math.max(500, options.pollIntervalMs ?? 5_000);
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const doc = await this.getSong(songId);
      if (doc.status === "done" && direction && doc.mode === "dna") {
        // The upgrade failed: the API refunded the credits and set the song back to "dna".
        throw new AnalysisFailed(
          songId,
          "direction_failed",
          "The video direction could not be added. The 15 credits were refunded automatically; the Song DNA is unchanged.",
          doc,
        );
      }
      if (doc.status === "done") return doc;
      if (doc.status === "failed") {
        throw new AnalysisFailed(
          songId,
          doc.error?.code ?? "analysis_failed",
          doc.error?.message ?? "The analysis failed. Paid credits were refunded automatically.",
          doc,
        );
      }
      const remaining = deadline - Date.now();
      if (remaining <= 0) throw new WaitTimeout(songId, timeoutMs);
      await this._sleep(Math.min(interval, remaining));
    }
  }

  /** Status while processing, then the full document. */
  getSong(songId: string, options: GetSongOptions = {}): Promise<Song> {
    return this.request<Song>("GET", `/songs/${encodeURIComponent(songId)}`, { query: docQuery(options) });
  }

  /**
   * Only the story and the shot plan: `{ id, status, song, story, shot_plan }`.
   * A "dna" song has none: 409 `no_direction` (the error body's `direction` says how to add it).
   */
  shotPlan(songId: string): Promise<SongShotPlan> {
    return this.request<SongShotPlan>("GET", `/songs/${encodeURIComponent(songId)}/shot-plan`);
  }

  /** One page of your songs, newest first: `{ object: "list", data, has_more, next_cursor }`. */
  listSongs(options: ListSongsOptions = {}): Promise<SongList> {
    return this.request<SongList>("GET", "/songs", {
      query: { limit: String(options.limit ?? 20), starting_after: options.startingAfter },
    });
  }

  /**
   * All your songs, newest first, fetching pages as needed.
   *
   * ```ts
   * for await (const item of sb.iterSongs()) console.log(item.id, item.status);
   * ```
   */
  async *iterSongs(options: IterSongsOptions = {}): AsyncGenerator<SongListItem, void, undefined> {
    let cursor = options.startingAfter;
    for (;;) {
      const page = await this.listSongs({ limit: options.pageSize ?? 100, startingAfter: cursor });
      const data = page.data ?? [];
      yield* data;
      cursor = page.next_cursor ?? data[data.length - 1]?.id;
      if (!page.has_more || !cursor) return;
    }
  }

  /** Delete a song's audio and analysis now. 409 `still_processing` while it runs. */
  deleteSong(songId: string): Promise<DeleteResult> {
    return this.request<DeleteResult>("DELETE", `/songs/${encodeURIComponent(songId)}`);
  }

  // ── single tools (API 2.0) ───────────────────────────────────────────────

  /** The single tools with their prices. No key needed. */
  tools(): Promise<ToolList> {
    return this.request<ToolList>("GET", "/tools");
  }

  /**
   * Run one or more single tools on a song, for 1 to 5 credits each (20 checks a month are free).
   *
   * ```ts
   * const run = await sb.runTools({ tools: "tempo-key", file: "song.mp3" });
   * console.log(run.results?.["tempo-key"]?.tempo_bpm);
   * ```
   *
   * Check each result's `status`: one tool can fail (and is refunded) while the others are fine.
   */
  async runTools(options: RunToolsOptions): Promise<Run> {
    const tools = typeof options.tools === "string" ? options.tools.split(",").map((t) => t.trim()) : options.tools;
    const created = await this.create<Run>("/runs", options, {
      title: options.title,
      lyrics: options.lyrics,
      webhook_url: options.webhookUrl,
      external_ref: options.externalRef,
    }, tools);
    if (options.wait === false) return created;
    return this.untilDone(created.id, (id) => this.getRun(id), ["Run", "getRun"], options, 3_000, 300_000);
  }

  /** A run: its status, then `results` with one entry per tool. */
  getRun(runId: string): Promise<Run> {
    return this.request<Run>("GET", `/runs/${encodeURIComponent(runId)}`);
  }

  /** One page of your runs, newest first, without their results. */
  listRuns(options: ListSongsOptions = {}): Promise<RunList> {
    return this.request<RunList>("GET", "/runs", {
      query: { limit: String(options.limit ?? 20), starting_after: options.startingAfter },
    });
  }

  /** Delete a run, its audio and its results now. */
  deleteRun(runId: string): Promise<DeleteResult> {
    return this.request<DeleteResult>("DELETE", `/runs/${encodeURIComponent(runId)}`);
  }

  /**
   * Turn a finished run into a full song within 24 hours, without sending the audio again.
   * You pay the price of the mode minus what the run cost. The song keeps the run's id.
   */
  upgradeRun(runId: string, options: UpgradeRunOptions & { wait: false }): Promise<SongCreated>;
  upgradeRun(runId: string, options?: UpgradeRunOptions & { wait?: true }): Promise<Song>;
  upgradeRun(runId: string, options?: UpgradeRunOptions): Promise<Song | SongCreated>;
  async upgradeRun(runId: string, options: UpgradeRunOptions = {}): Promise<Song | SongCreated> {
    const created = await this.request<SongCreated>("POST", `/runs/${encodeURIComponent(runId)}/upgrade`, {
      json: { mode: options.mode ?? "full" },
    });
    if (options.wait === false) return created;
    return this.poll(created.id, options, false);
  }

  // ── lyrics (API 2.0) ─────────────────────────────────────────────────────

  /**
   * Replace the transcribed words of a finished song with the right ones. Free, about a minute.
   * Send the whole lyrics, one line per sung line. Resolves to the song with its `lyrics` section;
   * with `wait: false`, or on a test song (which keeps its example lyrics), to the 202 body.
   * Throws `AnalysisFailed` (code "lyrics_failed") if the words don't fit; the old lyrics stay.
   */
  async correctLyrics(songId: string, lyrics: string, options: CorrectLyricsOptions = {}): Promise<Song | LyricsUpdate> {
    const created = await this.request<LyricsUpdate>("PUT", `/songs/${encodeURIComponent(songId)}/lyrics`, { json: { lyrics } });
    if (options.wait === false || created.status === "done") return created;
    const timeoutMs = options.timeoutMs ?? 300_000;
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const doc = await this.getSong(songId, { include: ["lyrics"] });
      const update = (doc.lyrics as { update?: { status?: string; reason?: string } } | undefined)?.update;
      if (update?.status === "done") return doc;
      if (update?.status === "failed") {
        throw new AnalysisFailed(songId, "lyrics_failed", update.reason ?? "The new lyrics could not be placed. The old ones stay.", doc);
      }
      await this.pause(deadline, options.pollIntervalMs ?? 5_000, new WaitTimeout(songId, timeoutMs));
    }
  }

  // ── Video Director (API 2.0) ─────────────────────────────────────────────

  /**
   * Write a film plan for a finished song, for image-to-video models. Nothing is rendered.
   * 25 credits for a clip, 50 for the whole song. A plan that fails is refunded.
   */
  async createDirectorPlan(songId: string, options: DirectorPlanOptions = {}): Promise<DirectorPlan> {
    const created = await this.order<DirectorPlan>(`/songs/${encodeURIComponent(songId)}/director-plans`, {
      scope: options.scope,
      format: options.format,
      length_sec: options.lengthSec,
      start_sec: options.startSec,
      look: options.look,
      brief: options.brief,
      clip_lengths: options.clipLengths,
      webhook_url: options.webhookUrl,
    }, options.idempotencyKey);
    if (options.wait === false) return created;
    return this.untilDone(created.id, (id) => this.getDirectorPlan(id), ["Film plan", "getDirectorPlan"], options, 5_000, 600_000);
  }

  /** A film plan: its status, then `plan`. */
  getDirectorPlan(planId: string): Promise<DirectorPlan> {
    return this.request<DirectorPlan>("GET", `/director-plans/${encodeURIComponent(planId)}`);
  }

  /** All film plans of a song, without the plans themselves. */
  listDirectorPlans(songId: string): Promise<DirectorPlanList> {
    return this.request<DirectorPlanList>("GET", `/songs/${encodeURIComponent(songId)}/director-plans`);
  }

  // ── finished videos (API 2.0) ────────────────────────────────────────────

  /**
   * Order a finished film of a song: a reel (500 credits) or a music video (2,500, over 4 minutes 3,500).
   * This costs real money, so `maxCredits` and `rightsConfirmed` are required. It takes 15 to 30 minutes,
   * so this resolves to the 202 body unless you pass `wait: true`. If the video can't be made, the credits come back.
   * Throws `SongbrainError` 403 `copyright_match`, 409 `price_above_max`, `video_in_progress`, `lyrics_busy`,
   * `too_long` … before anything is charged.
   */
  async createVideo(songId: string, options: CreateVideoOptions): Promise<Video> {
    const created = await this.order<Video>(`/songs/${encodeURIComponent(songId)}/videos`, {
      kind: options.kind,
      look: options.look,
      model: options.model,
      story: options.story,
      intro: options.intro,
      outro: options.outro,
      max_credits: options.maxCredits,
      rights_confirmed: options.rightsConfirmed,
      webhook_url: options.webhookUrl,
    }, options.idempotencyKey);
    if (!options.wait) return created;
    return this.untilDone(created.id, (id) => this.getVideo(id), ["Video", "getVideo"], options, 20_000, 5_400_000);
  }

  /** A video: its status and stage, then `video` with links that work for 24 hours. */
  getVideo(videoId: string): Promise<Video> {
    return this.request<Video>("GET", `/videos/${encodeURIComponent(videoId)}`);
  }

  /** All videos of a song, without their links. */
  listVideos(songId: string): Promise<VideoList> {
    return this.request<VideoList>("GET", `/songs/${encodeURIComponent(songId)}/videos`);
  }

  // ── account ──────────────────────────────────────────────────────────────

  /** Free songs left this month, credit balance and prices (`prices`: full, dna, add_direction). */
  account(): Promise<Account> {
    return this.request<Account>("GET", "/account");
  }

  /** Prices and limits. No key needed. */
  pricing(): Promise<Pricing> {
    return this.request<Pricing>("GET", "/pricing");
  }

  /** Whether the API, the analysis and the webhooks are up. No key needed. */
  status(): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>("GET", "/status");
  }

  // ── webhooks ─────────────────────────────────────────────────────────────

  /**
   * Send a signed `ping` event to `url` right now:
   * `{ delivered, status_code, latency_ms, event_id }`. Checks your receiver before real songs.
   */
  testWebhook(url: string): Promise<WebhookTestResult> {
    return this.request<WebhookTestResult>("POST", "/webhooks/test", { json: { url } });
  }

  /** The last webhook delivery attempts for your account, newest first. */
  webhookDeliveries(options: { limit?: number } = {}): Promise<WebhookDeliveryList> {
    return this.request<WebhookDeliveryList>("GET", "/webhooks/deliveries", {
      query: { limit: String(options.limit ?? 20) },
    });
  }

  // ── examples (no key) ────────────────────────────────────────────────────

  /** Example analyses of Songbrain's own songs. No key needed. */
  examples(): Promise<ExampleList> {
    return this.request<ExampleList>("GET", "/examples");
  }

  /**
   * A full example document, in the same format as `getSong`. No key needed.
   * `mode: "dna"` returns the Song DNA view (no story, no shot plan).
   */
  example(exampleId: string, options: ExampleOptions = {}): Promise<Song> {
    return this.request<Song>("GET", `/examples/${encodeURIComponent(exampleId)}`, {
      query: { ...docQuery(options), mode: options.mode },
    });
  }

  /** An example story and shot plan, in the same format as `shotPlan`. No key needed. */
  exampleShotPlan(exampleId: string): Promise<SongShotPlan> {
    return this.request<SongShotPlan>("GET", `/examples/${encodeURIComponent(exampleId)}/shot-plan`);
  }

  // ── internals ────────────────────────────────────────────────────────────

  /** Send a song to `path`, as JSON (URL, test) or as an upload. */
  private async create<T>(
    path: string,
    options: Pick<AnalyzeOptions, "file" | "audioUrl" | "filename" | "test" | "idempotencyKey">,
    optional: Record<string, string | undefined>,
    tools?: string[],
  ): Promise<T> {
    const { file, audioUrl, test } = options;
    if (file !== undefined && audioUrl !== undefined) {
      throw new TypeError("Pass exactly one of `file` or `audioUrl`.");
    }
    if (file === undefined && audioUrl === undefined && !test) {
      throw new TypeError("Pass exactly one of `file` or `audioUrl` (or `test: true`).");
    }
    const fields: Record<string, string> = {};
    for (const [k, v] of Object.entries(optional)) if (v !== undefined) fields[k] = v;
    const headers = { [IDEMPOTENCY_HEADER]: options.idempotencyKey || (await newIdempotencyKey()) };
    if (file === undefined) {
      const json: Json = audioUrl !== undefined ? { audio_url: audioUrl, ...fields } : { ...fields };
      if (tools) json.tools = tools;
      if (test) json.test = true;
      return this.request<T>("POST", path, { json, headers });
    }
    if (tools) fields.tools = tools.join(",");
    if (test) fields.test = "true";
    const { blob, name } = await toUpload(file, options.filename);
    return this.request<T>("POST", path, {
      headers,
      form: () => {
        const form = new FormData();
        form.append("file", blob, name);
        for (const [k, v] of Object.entries(fields)) form.append(k, v);
        return form;
      },
    });
  }

  /** POST an order as JSON (undefined fields drop out) with an Idempotency-Key. */
  private async order<T>(path: string, json: Json, idempotencyKey?: string): Promise<T> {
    const headers = { [IDEMPOTENCY_HEADER]: idempotencyKey || (await newIdempotencyKey()) };
    return this.request<T>("POST", path, { json, headers });
  }

  /** Poll a run, film plan or video until it is done. */
  private async untilDone<T extends { status: string; error?: { code: string; message: string } }>(
    id: string,
    get: (id: string) => Promise<T>,
    [what, getter]: [string, string],
    options: WaitOptions,
    everyMs: number,
    maxMs: number,
  ): Promise<T> {
    const timeoutMs = options.timeoutMs ?? maxMs;
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const doc = await get(id);
      if (doc.status === "done") return doc;
      if (doc.status === "failed") {
        throw new AnalysisFailed(id, doc.error?.code ?? "failed", doc.error?.message ?? `${what} failed. Paid credits were refunded.`, doc);
      }
      await this.pause(deadline, options.pollIntervalMs ?? everyMs, new WaitTimeout(id, timeoutMs, what, getter));
    }
  }

  private async pause(deadline: number, everyMs: number, late: WaitTimeout): Promise<void> {
    const remaining = deadline - Date.now();
    if (remaining <= 0) throw late;
    await this._sleep(Math.min(Math.max(500, everyMs), remaining));
  }

  private backoffMs(attempt: number): number {
    return Math.min(500 * 2 ** attempt, 8_000) + Math.random() * 250;
  }

  private async request<T>(
    method: "GET" | "POST" | "PUT" | "DELETE",
    path: string,
    opts: {
      query?: Record<string, string | undefined>;
      json?: Json;
      form?: () => FormData;
      headers?: Record<string, string>;
    } = {},
  ): Promise<T> {
    const url = new URL(this.baseUrl + path);
    for (const [k, v] of Object.entries(opts.query ?? {})) if (v !== undefined) url.searchParams.set(k, v);
    const hasKey = Boolean(opts.headers?.[IDEMPOTENCY_HEADER]);
    // A POST with an Idempotency-Key is safe to resend: the API returns the first answer again.
    const idempotent = method === "GET" || method === "DELETE" || hasKey;

    for (let attempt = 0; ; attempt++) {
      const headers: Record<string, string> = {
        Accept: "application/json",
        "User-Agent": userAgent(),
      };
      if (this.apiKey) headers.Authorization = `Bearer ${this.apiKey}`;
      Object.assign(headers, opts.headers);
      let body: BodyInit | undefined;
      if (opts.json) {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(opts.json);
      } else if (opts.form) {
        body = opts.form(); // fresh FormData per attempt; fetch sets the boundary
      }

      let res: Response;
      try {
        res = await this.fetchImpl(url, { method, headers, body, signal: AbortSignal.timeout(this.timeoutMs) });
      } catch (err) {
        // Network errors and timeouts: only resend if nothing can have been created
        // or the request carries an Idempotency-Key.
        if (idempotent && attempt < this.maxRetries) {
          await this._sleep(this.backoffMs(attempt));
          continue;
        }
        const message = err instanceof Error ? err.message : String(err);
        throw new SongbrainError(0, "connection_error", message);
      }

      this.lastRequestId = res.headers.get(REQUEST_ID_HEADER) || null;
      const rateLimit = rateLimitFrom(res.headers);
      if (rateLimit) this.lastRateLimit = rateLimit;

      if (res.ok) {
        const text = await res.text();
        if (!text) return {} as T;
        try {
          return JSON.parse(text) as T;
        } catch {
          throw new SongbrainError(res.status, "invalid_response", "Response is not JSON.");
        }
      }

      const error = await errorFrom(res);
      // 429 never started any work. For a POST without Idempotency-Key only retry
      // gateway errors (502/503).
      const inProgress = hasKey && res.status === 409 && error.code === "idempotency_in_progress";
      const retryable =
        res.status === 429 ||
        inProgress ||
        (res.status >= 500 && (idempotent || res.status === 502 || res.status === 503));
      if (retryable && attempt < this.maxRetries) {
        const after = error instanceof RateLimited ? error.retryAfter : null;
        let delayMs = after !== null ? after * 1000 : this.backoffMs(attempt);
        if (inProgress) delayMs = Math.max(1000, delayMs);
        if (delayMs <= MAX_RETRY_WAIT_SEC * 1000) {
          await this._sleep(delayMs);
          continue;
        }
      }
      throw error;
    }
  }
}

function docQuery(options: GetSongOptions): Record<string, string | undefined> {
  const include = Array.isArray(options.include) ? options.include.join(",") : options.include;
  return { view: options.view, include };
}

async function errorFrom(res: Response): Promise<SongbrainError> {
  const text = await res.text().catch(() => "");
  let body: unknown;
  let code = `http_${res.status}`;
  let message = text.trim().slice(0, 500) || res.statusText || `HTTP ${res.status}`;
  let requestId = res.headers.get(REQUEST_ID_HEADER) || null;
  try {
    body = JSON.parse(text);
  } catch {
    body = undefined;
  }
  if (body && typeof body === "object") {
    const err = (body as { error?: unknown }).error;
    if (err && typeof err === "object") {
      const e = err as { code?: unknown; message?: unknown; request_id?: unknown };
      if (e.code) code = String(e.code);
      if (e.message) message = String(e.message);
      if (e.request_id) requestId = String(e.request_id);
    } else if ("detail" in (body as object)) {
      // request validation, older API versions
      code = "validation_error";
      message = JSON.stringify((body as { detail: unknown }).detail);
    }
  }
  switch (res.status) {
    case 401:
      return new AuthenticationError(401, code, message, body, requestId);
    case 402:
      return new InsufficientCredits(402, code, message, body, requestId);
    case 404:
      return new NotFound(404, code, message, body, requestId);
    case 429:
      return new RateLimited(429, code, message, body, retryAfterSeconds(res.headers.get("Retry-After")), requestId);
    default:
      return new SongbrainError(res.status, code, message, body, requestId);
  }
}

async function toUpload(file: FileInput, filename?: string): Promise<{ blob: Blob; name: string }> {
  let blob: Blob;
  let sourceName: string | undefined;
  if (typeof file === "string") {
    const { readFile } = await import("node:fs/promises");
    const data = await readFile(file);
    blob = new Blob([data as BlobPart]);
    sourceName = baseName(file);
  } else if (file instanceof ArrayBuffer) {
    blob = new Blob([file]);
  } else if (file instanceof Uint8Array) {
    blob = new Blob([file as BlobPart]);
  } else if (typeof Blob !== "undefined" && file instanceof Blob) {
    blob = file;
    const n = (file as Blob & { name?: unknown }).name;
    if (typeof n === "string" && n) sourceName = baseName(n);
  } else {
    throw new TypeError("`file` must be a Blob, a Buffer/Uint8Array, an ArrayBuffer or a file path.");
  }

  let name = filename ?? sourceName;
  if (!name || !extOf(name)) {
    const head = new Uint8Array(await blob.slice(0, 16).arrayBuffer());
    const ext = sniffExtension(head);
    if (!ext) {
      throw new TypeError('Could not tell the audio format. Pass `filename` with an extension, e.g. filename: "song.mp3".');
    }
    name = `${(name ?? "song").replace(/\.$/, "")}.${ext}`;
  }
  const type = MIME[extOf(name)];
  if (type && !blob.type) blob = new Blob([blob], { type });
  return { blob, name };
}
