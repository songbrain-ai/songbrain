/**
 * Response types of the Songbrain API, schema `songbrain.song/1`.
 *
 * Based on a real response from https://api.songbrain.ai/v1/examples/old-truck-home.
 * New fields can appear at any time; existing fields don't change meaning.
 * All times are seconds from the start of the song unless the name says
 * otherwise (`start_in_clip`).
 */

export type SongStatus = "processing" | "done" | "failed";

/**
 * What a song includes. "full" (the default): Song DNA + video direction (story,
 * shot plan), 25 credits. "dna": Song DNA only (song_dna, timeline, best_moments,
 * lyrics, scores), 10 credits. Add the direction to a dna song later for 15 credits.
 */
export type Mode = "full" | "dna";

/** One of the sections a song document has. Use with `include`. */
export type SectionName =
  | "song_dna"
  | "timeline"
  | "best_moments"
  | "lyrics"
  | "scores"
  | "story"
  | "shot_plan";

export interface Billing {
  /** "free" or "credits". */
  type: "free" | "credits" | (string & {});
  credits: number;
}

export interface SongInfo {
  title: string | null;
  artist: string | null;
  duration_sec: number | null;
  language: string | null;
  has_vocals: boolean | null;
}

export interface KeyChange {
  at_sec: number;
  to: string;
}

export interface Instrument {
  name: string;
  confidence: number;
}

export interface LoudnessCheck {
  loudness_ok: boolean;
  delta_lufs: number;
}

export interface SoundsLike {
  artist: string;
  track: string;
}

export interface SongDNA {
  genre: string;
  /** One of 37 subgenres. */
  subgenre: string;
  genre_confidence: number;
  style?: string | null;
  tempo_bpm: number;
  tempo_confidence: number;
  /** e.g. "C minor". */
  key: string;
  key_confidence: number;
  key_changes: KeyChange[];
  /** e.g. ["epic", "powerful", "melancholic"]. */
  mood: string[];
  /** Vocal style, or "instrumental". */
  vocals: string;
  /** Instruments with confidence >= 0.25. */
  instruments: Instrument[];
  /** 0-1. */
  energy: number;
  /** 0-1. */
  brightness: number;
  /** Integrated loudness (EBU R128). */
  loudness_lufs: number;
  true_peak_dbfs: number;
  /** Per platform: spotify, youtube, apple. */
  streaming_loudness: Record<string, LoudnessCheck>;
  tagline?: string | null;
  description?: string | null;
  sounds_like?: SoundsLike[];
}

export interface Section {
  start_sec: number;
  end_sec: number;
  /** Same letter = same music, e.g. A, B, A. */
  label: string;
  /** 0-1, relative to the song's loudest part. */
  energy: number;
}

export interface VocalChange {
  at_sec: number;
  label: string;
}

export interface LyricHook {
  at_sec: number;
  line: string;
  role: string;
  strength: number;
}

export interface Timeline {
  /** Every beat in seconds. In view=summary this is a short placeholder string. */
  beats: number[] | string;
  /** First beat of each bar. In view=summary this is a short placeholder string. */
  downbeats: number[] | string;
  time_signature: string;
  sections: Section[];
  vocal_timeline: VocalChange[];
  lyric_hooks: LyricHook[] | null;
}

export interface BestMoment {
  /** 1 = strongest. */
  rank: number;
  start_sec: number;
  peak_sec: number;
  end_sec: number;
  duration_sec: number;
  kind: string;
  /** 0-100. */
  score: number;
  /** One sentence: why this moment works. */
  reason: string | null;
  /** The measured audio signals behind the pick, e.g. "strong sustained energy after impact". */
  signals: string[] | null;
  /** The words sung inside the window. */
  sung: string | null;
  /** Beats inside the window. Omitted in view=summary. */
  beat_grid_sec?: number[];
}

export interface Word {
  w: string;
  start: number;
  end: number;
}

export interface LyricLine {
  start: number;
  end: number;
  text: string;
  /** 0-1 transcription confidence; null when the words were provided. */
  confidence?: number | null;
  /** Omitted in view=summary. */
  words?: Word[];
}

export interface LyricsAlignment {
  /** Share of the provided words that were found in the audio. */
  match_ratio?: number | null;
  reference_words?: number | null;
  corrected_words?: number | null;
  /** false when the provided lyrics did not match the audio well enough. */
  used?: boolean;
  reason?: string;
}

export interface Lyrics {
  language?: string | null;
  /** Where the words come from. */
  source?: "transcribed" | "provided_lyrics" | "suno_lyrics";
  basis?: "transcribed" | "provided";
  note?: string;
  alignment?: LyricsAlignment;
  lines?: LyricLine[];
  /** true for recognised commercial recordings; then `lines` is absent. */
  hidden?: boolean;
  reason?: string;
}

export interface ScoreBlock {
  /** 0-100. */
  score: number;
  breakdown: Record<string, number>;
  note?: string;
  /** "model_estimate": an AI model's listening judgement, not a measurement. */
  basis?: "model_estimate";
}

/** Which fields are measured from the audio and which are a model's reading. */
export interface Provenance {
  measured: string[];
  transcribed: string[];
  model_estimate: string[];
  generated: string[];
  confidence_fields: string[];
  doc: string;
}

export interface WhatWorks {
  title: string;
  detail: string;
}

export interface WhatToFix {
  title: string;
  problem: string;
  fix: string;
}

export interface Scores {
  /** Song strength for short-form video. Not a view prediction. */
  virality: ScoreBlock;
  quality: ScoreBlock;
  lyrics: ScoreBlock;
  summary: string;
  what_works: WhatWorks[];
  what_to_fix: WhatToFix[];
  audience: string[];
  basis?: "model_estimate";
  basis_note?: string;
}

export interface StoryElement {
  /** The one object the video is about. */
  thing: string;
  before: string;
  event: string;
  after: string;
}

export interface StoryBeats {
  setup: string;
  turn: string;
  payoff: string;
}

export interface Story {
  meaning: string;
  why_these_visuals: string;
  confidence: number;
  /** One place for every shot. */
  world: string;
  protagonist: string | null;
  carrier: string;
  recurring_presence: string | null;
  props: string[];
  lyric_evidence: string[];
  /** Three colours for every shot. */
  palette: string[];
  element: StoryElement;
  story_beats: StoryBeats;
}

export interface ShotStyle {
  palette: string[] | null;
  /** Append to your own prompts to stay in the look. */
  prompt_suffix: string | null;
  world: string | null;
}

export interface Phases {
  tease_end?: number;
  payoff_start?: number;
  payoff_end?: number;
  outro_start?: number;
}

export type SceneKind = "tease" | "build" | "cutaway" | "burst" | "strobe" | "hero" | "outro" | (string & {});
export type Act = "setup" | "turn" | "payoff" | (string & {});

export interface Scene {
  index: number;
  /** tease, build, cutaway, burst, strobe (about 4 frames), hero, outro. */
  kind: SceneKind;
  act: Act;
  role: string;
  /** Absolute seconds in the song. Cuts sit on beats. */
  start_sec: number;
  end_sec: number;
  /** Relative to clip.window_sec[0]. */
  start_in_clip: number;
  duration_sec: number;
  beats_in_scene: number;
  transition_in: string;
  motion: string;
  /** A ready image/video prompt with world, palette and style. */
  prompt: string | null;
  /** The readable part of the prompt, without the style tail. */
  visual: string | null;
  framing: string | null;
  emotion: string | null;
  symbol: string | null;
  story_beat: string | null;
  /** The words sung during the scene. */
  sung: string | null;
}

export interface Clip {
  /** [start, end] of the clip in the song. */
  window_sec: [number, number];
  aspect_ratio: string;
  /** Tempo of the cut grid; can run at double time. */
  grid_bpm: number | null;
  /** Beats inside the window. Omitted in view=summary. */
  beats_sec?: number[];
  /** The repeated sung line the payoff lands on. */
  hook_line: string | null;
  phases_sec: Phases;
  scenes: Scene[];
}

export interface FullSongSection {
  start_sec: number;
  end_sec: number;
  section: string;
  energy: number;
  energy_rank: number;
  act: Act;
  cut_every_beats: number;
  /** Cut points on the song's own beats. Omitted in view=summary. */
  cuts_sec?: number[] | null;
  role: string;
  visual: string | null;
  prompt?: string | null;
  sung: string | null;
}

export interface FullSong {
  note: string;
  sections: FullSongSection[];
}

export interface ShotPlan {
  status: "ready" | "pending" | "unavailable" | (string & {});
  /** Set when status is "unavailable". */
  reason?: string;
  engine?: string;
  style?: ShotStyle;
  /** A beat-synced edit of the best moment (about 15 s, 9:16). */
  clip?: Clip;
  /** Section-level plan for a full-length video. */
  full_song?: FullSong | null;
}

export interface ErrorInfo {
  code: string;
  message: string;
  /** "req_…", also in the Songbrain-Request-Id header. */
  request_id?: string;
}

/** On a "dna" song: how to add the video direction (story + shot plan) later. */
export interface DirectionOffer {
  included: false;
  /** "POST https://api.songbrain.ai/v1/songs/{id}/direction" */
  add: string;
  /** 15 */
  credits: number;
  /** 0.3 */
  usd: number;
  /** ["story", "shot_plan"] */
  adds: SectionName[];
}

/**
 * The song document. While processing, only `id`, `status`, `progress`,
 * `eta_sec` and `mode` are set. With `include`, only the named sections are
 * present. A "dna" song has no `story` and no `shot_plan`; it has `direction`.
 */
export interface Song {
  object: "song";
  schema?: string;
  id: string;
  status: SongStatus;
  progress?: number;
  eta_sec?: number;
  /** Set when status is "failed". */
  error?: ErrorInfo;
  song?: SongInfo;
  song_dna?: SongDNA;
  timeline?: Timeline;
  best_moments?: BestMoment[];
  lyrics?: Lyrics;
  scores?: Scores;
  story?: Story;
  shot_plan?: ShotPlan;
  created_at?: string | null;
  external_ref?: string | null;
  billing?: Billing;
  /** false for test-mode songs. */
  livemode?: boolean;
  /** Measured vs. transcribed vs. model estimate vs. generated. */
  provenance?: Provenance;
  /** "full" or "dna" (API 1.3). */
  mode?: Mode;
  /** Only on "dna" songs: how to add the story and shot plan. */
  direction?: DirectionOffer;
}

/** The 202 body of POST /songs. */
export interface SongCreated {
  object: "song";
  id: string;
  status: "processing";
  mode?: Mode;
  eta_sec: number;
  billing: Billing;
  external_ref?: string | null;
  url: string;
  livemode?: boolean;
}

/** The 202 body of POST /songs/{id}/direction. */
export interface DirectionCreated {
  object: "song";
  id: string;
  /** "processing"; "done" right away for a test-mode song. */
  status: "processing" | "done";
  mode: "full";
  eta_sec: number;
  billing: Billing;
  url: string;
  livemode?: boolean;
}

/** GET /songs/{id}/shot-plan and GET /examples/{id}/shot-plan. */
export interface SongShotPlan {
  id: string;
  status?: SongStatus;
  song?: SongInfo;
  story?: Story;
  shot_plan?: ShotPlan;
}

export interface SongListItem {
  id: string;
  status: string;
  mode?: Mode;
  external_ref: string | null;
  created_at: string | null;
  billing: Billing;
  livemode?: boolean;
}

export interface SongList {
  object: "list";
  data: SongListItem[];
  has_more?: boolean;
  /** Pass as `startingAfter` for the next page. */
  next_cursor?: string | null;
}

export interface DeleteResult {
  id: string;
  deleted: boolean;
}

export interface ExampleSummary {
  id: string;
  title: string;
  artist: string;
  genre: string;
  subgenre: string;
  tempo_bpm: number;
  key: string;
  duration_sec: number;
  has_vocals: boolean;
  about: string;
  scenes: number;
  url: string;
  shot_plan_url: string;
}

export interface ExampleList {
  object: "list";
  data: ExampleSummary[];
}

export interface Price {
  credits: number;
  usd: number;
}

export interface ModePrice extends Price {
  name: string;
  /** Section names the mode returns. */
  includes: SectionName[];
  default?: boolean;
}

/** Ids of the single tools (API 2.0). */
export type ToolId = "loudness" | "tempo-key" | "beat-grid" | "best-moments" | "lyrics" | "ai-detector";

export interface Tool extends Price {
  object: "tool";
  id: ToolId | (string & {});
  name: string;
  summary: string;
  /** Keys of its result. */
  returns: string[];
  typical_sec: number;
  endpoint: string;
}

export interface ToolList {
  object: "list";
  data: Tool[];
  free_checks_per_month: number;
  note: string;
}

/** One tool's answer: `status` plus the tool's own fields (see `Tool.returns`). */
export interface ToolResult {
  status: "done" | "failed";
  error?: { code: string; message: string };
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  [field: string]: any;
}

/** One or more tools on one song. `results` is there once `status` is "done". */
export interface Run {
  object: "run";
  id: string;
  status: "processing" | "done" | "failed";
  livemode: boolean;
  tools: string[];
  external_ref: string | null;
  billing: Billing;
  created_at: string | null;
  eta_sec?: number;
  results?: Record<string, ToolResult>;
  /** What a full song still costs, while the audio is kept (24 hours). */
  upgrade?: { endpoint: string; available_until: string | null; credits: { full: number; dna: number } };
  /** After an upgrade. */
  song_url?: string;
  error?: { code: string; message: string };
}

export interface RunList {
  object: "list";
  /** Without results. */
  data: Run[];
  has_more: boolean;
  next_cursor: string | null;
}

/** The 202 body of PUT /songs/{id}/lyrics. */
export interface LyricsUpdate {
  object: "lyrics_update";
  song_id: string;
  status: "processing" | "done";
  eta_sec: number;
  url: string;
}

export interface DirectorReference {
  id: string;
  name: string;
  /** A prompt: draw it once, attach it to every scene that names the id. */
  reference_image: string;
}

export interface DirectorScene {
  index: number;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
  /** Seconds from the start of the video, not of the song. */
  start_in_video: number;
  /** The clip length to order from your video model. */
  render_sec: number;
  act: "setup" | "turn" | "payoff";
  is_turn: boolean;
  cut_on_beat: boolean;
  section: string | null;
  energy_rank: number;
  sung: string | null;
  shows: string;
  start_image_prompt: string;
  video_prompt: string;
  camera: string;
  framing: "close" | "medium" | "wide" | "detail" | null;
  /** Ids from `references.cast`. */
  cast: string[];
  /** An id from `references.places`. */
  place: string | null;
  transition_in: string;
}

export interface DirectorPlanBody {
  logline: string;
  story: string;
  red_thread: string;
  look: string;
  palette: string[];
  references: { cast: DirectorReference[]; places: DirectorReference[] };
  negative_prompt: string;
  format: string;
  scope: "clip" | "full_song";
  /** [start, end] in the song. */
  window_sec: [number, number];
  duration_sec: number;
  turn_sec: number;
  scenes: DirectorScene[];
  totals: { scenes: number; render_sec: number };
  how_to_use: string;
  /** True on a test song. */
  sample?: boolean;
}

/** A film plan for image-to-video models. `plan` is there once `status` is "done". */
export interface DirectorPlan {
  object: "director_plan";
  schema: string;
  id: string;
  song_id: string;
  status: "processing" | "done" | "failed";
  livemode: boolean;
  options: Record<string, unknown>;
  billing: Billing;
  created_at: string | null;
  url: string;
  eta_sec?: number;
  error?: { code: string; message: string };
  plan?: DirectorPlanBody;
}

export interface DirectorPlanList {
  object: "list";
  /** Without the plans themselves. */
  data: DirectorPlan[];
}

export interface VideoFile {
  /** Signed MP4 link, 24 hours. Get the video again for a fresh one. */
  url: string;
  /** Full HD, some minutes after the video. */
  hd_url: string | null;
  hd_status: "ready" | "processing" | "unavailable";
  url_expires_at: string | null;
  duration_sec: number | null;
  format: "9:16" | "16:9";
  title: string | null;
  scenes: { start_sec: number; end_sec: number; shows: string | null }[];
  ai_generated: boolean;
  /** True on a test song. */
  sample?: boolean;
}

/** A finished film. `video` is there once `status` is "done". */
export interface Video {
  object: "video";
  id: string;
  song_id: string;
  status: "processing" | "done" | "failed";
  livemode: boolean;
  kind: "reel" | "music_video";
  look: "live_action" | "anime";
  model: { id?: string; name?: string; provider?: string };
  story: string | null;
  billing: Billing;
  created_at: string | null;
  finished_at: string | null;
  url: string;
  /** While processing. */
  stage?: "waiting" | "writing" | "drawing" | "filming" | "cutting";
  place_in_line?: number | null;
  eta_sec?: number;
  error?: { code: string; message: string };
  video?: VideoFile | null;
}

export interface VideoList {
  object: "list";
  /** Without the links. */
  data: Video[];
}

export interface AddDirectionPrice extends Price {
  /** "POST /v1/songs/{id}/direction" */
  endpoint: string;
  note?: string;
}

export interface Account {
  credits: number;
  free_songs_per_month: number;
  free_songs_used: number;
  free_songs_left: number;
  /** Mode "full". */
  price_per_song_credits: number;
  /** Mode "full". */
  price_per_song_usd: number;
  /** Price per mode (API 1.3). */
  prices?: { full: Price; dna: Price; add_direction: Price };
  songs_this_month: number;
  buy_credits_url: string;
  songs_left_from_credits?: number;
  low_balance?: boolean;
  low_balance_threshold_songs?: number;
  key?: { id: string; name: string | null };
}

export interface Pricing {
  free_songs_per_month: number;
  /** "either mode" */
  free_songs_cover?: string;
  /** Mode "full". */
  price_per_song_credits: number;
  /** Mode "full". */
  price_per_song_usd: number;
  /** API 1.3. */
  modes?: { full: ModePrice; dna: ModePrice };
  /** API 1.3: story + shot plan for a finished dna song. */
  add_direction?: AddDirectionPrice;
  /** API 2.0. */
  tools?: Tool[];
  free_checks_per_month?: number;
  /** Film plans (API 2.0). */
  director?: Record<string, unknown>;
  /** Finished videos (API 2.0). */
  videos?: Record<string, unknown>;
  credit_packs: { credits: number; usd: number }[];
  included_per_song: string[];
  volume: string;
  limits: Record<string, number>;
  examples_are_free: boolean;
}

/**
 * A webhook event body. For song.* events `data` has `id`, `status`, `mode`,
 * `external_ref`, `url`, and `shot_plan_url` for "full" songs only. After
 * `addDirection` a second `song.done` arrives with its own `id` and
 * `data.direction_added: true`.
 */
export interface WebhookEvent<T = Record<string, unknown>> {
  /** "evt_…". Stays the same across retries of one event: dedupe on it. */
  id: string;
  type:
    | "song.done"
    | "song.failed"
    | "run.done"
    | "run.failed"
    | "director_plan.done"
    | "director_plan.failed"
    | "video.done"
    | "video.failed"
    | "account.low_balance"
    | "ping" | (string & {});
  /** Unix seconds. */
  created: number;
  livemode: boolean;
  data: T;
}

/** From the X-RateLimit-* headers. See `Songbrain.lastRateLimit`. */
export interface RateLimitInfo {
  /** Requests per minute. */
  limit: number;
  remaining: number | null;
  /** Seconds until the window has room again. */
  reset: number | null;
}

/** POST /webhooks/test. */
export interface WebhookTestResult {
  delivered: boolean;
  status_code: number | null;
  latency_ms: number;
  event_id: string;
}

export interface WebhookDelivery {
  event_id: string;
  type: WebhookEvent["type"];
  song_id: string | null;
  url: string;
  attempt: number;
  status_code: number | null;
  delivered: boolean;
  latency_ms: number | null;
  created_at: string;
}

export interface WebhookDeliveryList {
  object: "list";
  data: WebhookDelivery[];
}
