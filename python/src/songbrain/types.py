"""Typed shapes of Songbrain API responses (schema ``songbrain.song/1``).

These are :class:`typing.TypedDict` definitions, so responses stay plain
``dict`` objects at runtime. They exist for editors and type checkers.
New fields can appear in the API at any time; existing fields don't change meaning.
All times are seconds from the start of the song unless the name says otherwise
(``start_in_clip``).
"""

from typing import Any, Dict, List, Literal, Optional, TypedDict, Union

__all__ = [
    "Mode",
    "Billing",
    "LyricsAlignment",
    "Provenance",
    "SongInfo",
    "KeyChange",
    "Instrument",
    "LoudnessCheck",
    "SoundsLike",
    "SongDNA",
    "Section",
    "VocalChange",
    "LyricHook",
    "Timeline",
    "BestMoment",
    "Word",
    "LyricLine",
    "Lyrics",
    "ScoreBlock",
    "WhatWorks",
    "WhatToFix",
    "Scores",
    "StoryElement",
    "StoryBeats",
    "Story",
    "ShotStyle",
    "Phases",
    "Scene",
    "Clip",
    "FullSongSection",
    "FullSong",
    "ShotPlan",
    "ErrorInfo",
    "DirectionOffer",
    "Song",
    "SongCreated",
    "DirectionCreated",
    "SongShotPlan",
    "SongListItem",
    "SongList",
    "DeleteResult",
    "ExampleSummary",
    "ExampleList",
    "Price",
    "AccountPrices",
    "ModePrice",
    "PricingModes",
    "AddDirectionPrice",
    "Account",
    "Pricing",
    "RateLimitInfo",
    "WebhookEvent",
    "WebhookTestResult",
    "WebhookDelivery",
    "WebhookDeliveryList",
]

#: What a song includes. ``"full"`` (the default): Song DNA + video direction (story, shot plan).
#: ``"dna"``: Song DNA only (song_dna, timeline, best_moments, lyrics, scores).
Mode = Literal["full", "dna"]


class Billing(TypedDict, total=False):
    type: str  # "free", "credits" or "test"
    credits: int


class SongInfo(TypedDict, total=False):
    title: Optional[str]
    artist: Optional[str]
    duration_sec: Optional[float]
    language: Optional[str]
    has_vocals: Optional[bool]


class KeyChange(TypedDict, total=False):
    at_sec: float
    to: str


class Instrument(TypedDict, total=False):
    name: str
    confidence: float


class LoudnessCheck(TypedDict, total=False):
    loudness_ok: bool
    delta_lufs: float


class SoundsLike(TypedDict, total=False):
    artist: str
    track: str


class SongDNA(TypedDict, total=False):
    genre: str
    subgenre: str
    genre_confidence: float
    style: Optional[str]
    tempo_bpm: float
    tempo_confidence: float
    key: str
    key_confidence: float
    key_changes: List[KeyChange]
    mood: List[str]
    vocals: str
    instruments: List[Instrument]
    energy: float
    brightness: float
    loudness_lufs: float
    true_peak_dbfs: float
    streaming_loudness: Dict[str, LoudnessCheck]  # spotify, youtube, apple
    tagline: Optional[str]
    description: Optional[str]
    sounds_like: List[SoundsLike]


class Section(TypedDict, total=False):
    start_sec: float
    end_sec: float
    label: str  # same letter = same music, e.g. A, B, A
    energy: float  # 0-1, relative to the song's loudest part


class VocalChange(TypedDict, total=False):
    at_sec: float
    label: str


class LyricHook(TypedDict, total=False):
    at_sec: float
    line: str
    role: str
    strength: float


class Timeline(TypedDict, total=False):
    # In view=summary, beats and downbeats are replaced by a short string.
    beats: Union[List[float], str]
    downbeats: Union[List[float], str]
    time_signature: str
    sections: List[Section]
    vocal_timeline: List[VocalChange]
    lyric_hooks: Optional[List[LyricHook]]


class BestMoment(TypedDict, total=False):
    rank: int  # 1 = strongest
    start_sec: float
    peak_sec: float
    end_sec: float
    duration_sec: float
    kind: str
    score: int  # 0-100
    reason: Optional[str]  # one sentence: why this moment works
    signals: Optional[List[str]]  # measured audio signals behind the pick
    sung: Optional[str]
    beat_grid_sec: List[float]  # omitted in view=summary


class Word(TypedDict, total=False):
    w: str
    start: float
    end: float


class LyricLine(TypedDict, total=False):
    start: float
    end: float
    text: str
    confidence: Optional[float]  # 0-1 transcription confidence; None when the words were provided
    words: List[Word]  # omitted in view=summary


class LyricsAlignment(TypedDict, total=False):
    match_ratio: Optional[float]  # share of provided words found in the audio
    reference_words: Optional[int]
    corrected_words: Optional[int]
    used: bool  # False when the provided lyrics did not match the audio well enough
    reason: str


class Lyrics(TypedDict, total=False):
    language: Optional[str]
    source: str  # "transcribed", "provided_lyrics" or "suno_lyrics"
    basis: str  # "transcribed" or "provided"
    note: str
    alignment: LyricsAlignment
    lines: List[LyricLine]
    hidden: bool  # true for recognised commercial recordings
    reason: str


class ScoreBlock(TypedDict, total=False):
    score: int  # 0-100
    breakdown: Dict[str, int]
    note: str
    basis: str  # "model_estimate": an AI model's listening judgement, not a measurement


class Provenance(TypedDict, total=False):
    """Which fields are measured from the audio and which are a model's reading."""

    measured: List[str]
    transcribed: List[str]
    model_estimate: List[str]
    generated: List[str]
    confidence_fields: List[str]
    doc: str


class WhatWorks(TypedDict, total=False):
    title: str
    detail: str


class WhatToFix(TypedDict, total=False):
    title: str
    problem: str
    fix: str


class Scores(TypedDict, total=False):
    virality: ScoreBlock  # song strength for short-form video, not a view prediction
    quality: ScoreBlock
    lyrics: ScoreBlock
    summary: str
    what_works: List[WhatWorks]
    what_to_fix: List[WhatToFix]
    audience: List[str]
    basis: str  # "model_estimate"
    basis_note: str


class StoryElement(TypedDict, total=False):
    thing: str
    before: str
    event: str
    after: str


class StoryBeats(TypedDict, total=False):
    setup: str
    turn: str
    payoff: str


class Story(TypedDict, total=False):
    meaning: str
    why_these_visuals: str
    confidence: float
    world: str
    protagonist: Optional[str]
    carrier: str
    recurring_presence: Optional[str]
    props: List[str]
    lyric_evidence: List[str]
    palette: List[str]
    element: StoryElement
    story_beats: StoryBeats


class ShotStyle(TypedDict, total=False):
    palette: Optional[List[str]]
    prompt_suffix: Optional[str]
    world: Optional[str]


class Phases(TypedDict, total=False):
    tease_end: float
    payoff_start: float
    payoff_end: float
    outro_start: float


class Scene(TypedDict, total=False):
    index: int
    kind: str  # tease, build, cutaway, burst, strobe, hero, outro
    act: str  # setup, turn, payoff
    role: str
    start_sec: float  # absolute seconds in the song
    end_sec: float
    start_in_clip: float  # relative to clip.window_sec[0]
    duration_sec: float
    beats_in_scene: int
    transition_in: str
    motion: str
    prompt: Optional[str]  # ready-to-use image/video prompt incl. world, palette and style
    visual: Optional[str]  # the readable part of the prompt, without the style tail
    framing: Optional[str]
    emotion: Optional[str]
    symbol: Optional[str]
    story_beat: Optional[str]
    sung: Optional[str]


class Clip(TypedDict, total=False):
    window_sec: List[float]  # [start, end]
    aspect_ratio: str
    grid_bpm: Optional[float]
    beats_sec: List[float]  # omitted in view=summary
    hook_line: Optional[str]
    phases_sec: Phases
    scenes: List[Scene]


class FullSongSection(TypedDict, total=False):
    start_sec: float
    end_sec: float
    section: str
    energy: float
    energy_rank: float
    act: str
    cut_every_beats: int
    cuts_sec: Optional[List[float]]
    role: str
    visual: Optional[str]
    prompt: Optional[str]
    sung: Optional[str]


class FullSong(TypedDict, total=False):
    note: str
    sections: List[FullSongSection]


class ShotPlan(TypedDict, total=False):
    status: str  # "ready", "pending" or "unavailable"
    reason: str  # set when status is "unavailable"
    engine: str
    style: ShotStyle
    clip: Clip
    full_song: Optional[FullSong]


class ErrorInfo(TypedDict, total=False):
    code: str
    message: str
    request_id: str  # "req_…", also in the Songbrain-Request-Id header


class DirectionOffer(TypedDict, total=False):
    """On a ``"dna"`` song: how to add the video direction (story + shot plan) later."""

    included: bool  # always False here
    add: str  # "POST https://api.songbrain.ai/v1/songs/{id}/direction"
    credits: int  # 15
    usd: float  # 0.3
    adds: List[str]  # ["story", "shot_plan"]


class Song(TypedDict, total=False):
    """The song document. While processing only id, status, progress, eta_sec and mode are set.

    A ``"dna"`` song has no ``story`` and no ``shot_plan``; it has ``direction`` instead.
    """

    object: str  # "song"
    schema: str  # "songbrain.song/1"
    id: str
    status: str  # "processing", "done" or "failed"
    progress: float
    eta_sec: int
    error: ErrorInfo  # set when status is "failed"
    song: SongInfo
    song_dna: SongDNA
    timeline: Timeline
    best_moments: List[BestMoment]
    lyrics: Lyrics
    scores: Scores
    story: Story
    shot_plan: ShotPlan
    created_at: Optional[str]
    external_ref: Optional[str]
    billing: Billing
    livemode: bool  # False for test-mode songs
    provenance: Provenance  # measured vs. transcribed vs. model estimate vs. generated
    mode: str  # "full" or "dna" (API 1.3)
    direction: DirectionOffer  # only on "dna" songs


class SongCreated(TypedDict, total=False):
    """The 202 body of POST /songs."""

    object: str
    id: str
    status: str  # "processing"
    mode: str  # "full" or "dna"
    eta_sec: int
    billing: Billing
    external_ref: Optional[str]
    url: str
    livemode: bool


class DirectionCreated(TypedDict, total=False):
    """The 202 body of POST /songs/{id}/direction."""

    object: str  # "song"
    id: str
    status: str  # "processing"; "done" right away for a test-mode song
    mode: str  # "full"
    eta_sec: int
    billing: Billing
    url: str
    livemode: bool


class SongShotPlan(TypedDict, total=False):
    id: str
    status: str
    song: SongInfo
    story: Story
    shot_plan: ShotPlan


class SongListItem(TypedDict, total=False):
    id: str
    status: str
    mode: str  # "full" or "dna"
    external_ref: Optional[str]
    created_at: Optional[str]
    billing: Billing
    livemode: bool


class SongList(TypedDict, total=False):
    object: str  # "list"
    data: List[SongListItem]
    has_more: bool
    next_cursor: Optional[str]  # pass as starting_after for the next page


class DeleteResult(TypedDict, total=False):
    id: str
    deleted: bool


class ExampleSummary(TypedDict, total=False):
    id: str
    title: str
    artist: str
    genre: str
    subgenre: str
    tempo_bpm: float
    key: str
    duration_sec: float
    has_vocals: bool
    about: str
    scenes: int
    url: str
    shot_plan_url: str


class ExampleList(TypedDict, total=False):
    object: str  # "list"
    data: List[ExampleSummary]


class Price(TypedDict, total=False):
    credits: int
    usd: float


class AccountPrices(TypedDict, total=False):
    full: Price  # Song DNA + video direction (25 credits)
    dna: Price  # Song DNA only (10 credits)
    add_direction: Price  # story + shot plan for a finished dna song (15 credits)


class ModePrice(TypedDict, total=False):
    name: str
    credits: int
    usd: float
    includes: List[str]  # section names
    default: bool


class PricingModes(TypedDict, total=False):
    full: ModePrice
    dna: ModePrice


class Tool(TypedDict, total=False):
    """One entry of GET /tools."""

    object: str  # "tool"
    id: str  # "loudness", "tempo-key", "beat-grid", "best-moments", "lyrics", "ai-detector"
    name: str
    summary: str
    returns: List[str]  # keys of its result
    credits: int
    usd: float
    typical_sec: int
    endpoint: str


class ToolList(TypedDict, total=False):
    object: str  # "list"
    data: List[Tool]
    free_checks_per_month: int
    note: str


class RunUpgrade(TypedDict, total=False):
    endpoint: str
    available_until: Optional[str]  # the audio is kept for 24 hours
    credits: Dict[str, int]  # what each mode still costs: {"full": 24, "dna": 9}


class Run(TypedDict, total=False):
    """One or more tools on one song. ``results`` is there once ``status`` is "done"."""

    object: str  # "run"
    id: str
    status: str  # "processing", "done" or "failed"
    livemode: bool
    tools: List[str]
    external_ref: Optional[str]
    billing: Billing
    created_at: Optional[str]
    eta_sec: int
    #: One entry per tool id: {"status": "done", …the tool's fields} or {"status": "failed", "error": {…}}.
    results: Dict[str, Dict[str, Any]]
    upgrade: RunUpgrade
    song_url: str  # after an upgrade
    error: ErrorInfo


class RunList(TypedDict, total=False):
    object: str  # "list"
    data: List[Run]  # without results
    has_more: bool
    next_cursor: Optional[str]


class LyricsUpdate(TypedDict, total=False):
    """The 202 body of PUT /songs/{id}/lyrics."""

    object: str  # "lyrics_update"
    song_id: str
    status: str
    eta_sec: int
    url: str


class DirectorReference(TypedDict, total=False):
    id: str
    name: str
    reference_image: str  # a prompt: draw it once, attach it to every scene that names the id


class DirectorReferences(TypedDict, total=False):
    cast: List[DirectorReference]
    places: List[DirectorReference]


class DirectorScene(TypedDict, total=False):
    index: int
    start_sec: float
    end_sec: float
    duration_sec: float
    start_in_video: float  # seconds from the start of the video, not of the song
    render_sec: float  # the clip length to order from your video model
    act: str  # "setup", "turn" or "payoff"
    is_turn: bool
    cut_on_beat: bool
    section: Optional[str]
    energy_rank: float
    sung: Optional[str]
    shows: str
    start_image_prompt: str
    video_prompt: str
    camera: str
    framing: Optional[str]
    cast: List[str]  # ids from references.cast
    place: Optional[str]  # an id from references.places
    transition_in: str


class DirectorPlanBody(TypedDict, total=False):
    logline: str
    story: str
    red_thread: str
    look: str
    palette: List[str]
    references: DirectorReferences
    negative_prompt: str
    format: str
    scope: str
    window_sec: List[float]  # [start, end] in the song
    duration_sec: float
    turn_sec: float
    scenes: List[DirectorScene]
    totals: Dict[str, Any]
    how_to_use: str
    sample: bool  # True on a test song


class DirectorPlan(TypedDict, total=False):
    """A film plan for image-to-video models. ``plan`` is there once ``status`` is "done"."""

    object: str  # "director_plan"
    schema: str
    id: str
    song_id: str
    status: str  # "processing", "done" or "failed"
    livemode: bool
    options: Dict[str, Any]
    billing: Billing
    created_at: Optional[str]
    url: str
    eta_sec: int
    error: ErrorInfo
    plan: DirectorPlanBody


class DirectorPlanList(TypedDict, total=False):
    object: str  # "list"
    data: List[DirectorPlan]  # without the plan itself


class VideoScene(TypedDict, total=False):
    start_sec: float
    end_sec: float
    shows: Optional[str]


class VideoFile(TypedDict, total=False):
    url: str  # signed MP4 link, 24 hours; get the video again for a fresh one
    hd_url: Optional[str]  # Full HD, some minutes after the video
    hd_status: str  # "ready", "processing" or "unavailable"
    url_expires_at: Optional[str]
    duration_sec: Optional[float]
    format: str  # "9:16" or "16:9"
    title: Optional[str]
    scenes: List[VideoScene]
    ai_generated: bool
    sample: bool  # True on a test song


class Video(TypedDict, total=False):
    """A finished film. ``video`` is there once ``status`` is "done"."""

    object: str  # "video"
    id: str
    song_id: str
    status: str  # "processing", "done" or "failed"
    livemode: bool
    kind: str  # "reel" or "music_video"
    look: str
    model: Dict[str, Any]
    story: Optional[str]
    billing: Billing
    created_at: Optional[str]
    finished_at: Optional[str]
    url: str
    stage: str  # while processing: "waiting", "writing", "drawing", "filming" or "cutting"
    place_in_line: Optional[int]
    eta_sec: int
    error: ErrorInfo
    video: Optional[VideoFile]


class VideoList(TypedDict, total=False):
    object: str  # "list"
    data: List[Video]  # without the links


class AddDirectionPrice(TypedDict, total=False):
    endpoint: str  # "POST /v1/songs/{id}/direction"
    credits: int
    usd: float
    note: str


class Account(TypedDict, total=False):
    credits: int
    free_songs_per_month: int
    free_songs_used: int
    free_songs_left: int
    price_per_song_credits: int  # mode "full"
    price_per_song_usd: float  # mode "full"
    prices: AccountPrices  # price per mode (API 1.3)
    songs_this_month: int
    buy_credits_url: str
    songs_left_from_credits: int
    low_balance: bool
    low_balance_threshold_songs: int
    key: Dict[str, Any]


class Pricing(TypedDict, total=False):
    free_songs_per_month: int
    free_songs_cover: str  # "either mode"
    price_per_song_credits: int  # mode "full"
    price_per_song_usd: float  # mode "full"
    modes: PricingModes  # API 1.3
    add_direction: AddDirectionPrice  # API 1.3
    tools: List[Tool]  # API 2.0
    free_checks_per_month: int  # API 2.0
    director: Dict[str, Any]  # film plans, API 2.0
    videos: Dict[str, Any]  # finished videos, API 2.0
    credit_packs: List[Dict[str, Any]]
    included_per_song: List[str]
    volume: str
    limits: Dict[str, Any]
    examples_are_free: bool


class RateLimitInfo(TypedDict):
    """From the ``X-RateLimit-*`` headers. See :attr:`songbrain.Songbrain.last_rate_limit`."""

    limit: int  # requests per minute
    remaining: Optional[int]
    reset: Optional[int]  # seconds until the window has room again


class WebhookEvent(TypedDict, total=False):
    """A webhook body. ``id`` stays the same across retries of one event: dedupe on it."""

    id: str  # "evt_…"
    type: str  # "song.done", "song.failed", "account.low_balance" or "ping"
    created: int  # Unix seconds
    livemode: bool
    # song.*: id, status, mode, external_ref, url; shot_plan_url only for "full" songs.
    # After add_direction a second song.done arrives with its own id and data["direction_added"] = True.
    data: Dict[str, Any]


class WebhookTestResult(TypedDict, total=False):
    delivered: bool
    status_code: Optional[int]
    latency_ms: int
    event_id: str


class WebhookDelivery(TypedDict, total=False):
    event_id: str
    type: str
    song_id: Optional[str]
    url: str
    attempt: int
    status_code: Optional[int]
    delivered: bool
    latency_ms: Optional[int]
    created_at: str


class WebhookDeliveryList(TypedDict, total=False):
    object: str  # "list"
    data: List[WebhookDelivery]
