import io
import mimetypes
import os
import random
import time
import uuid
from email.utils import parsedate_to_datetime
from typing import (
    IO,
    Any,
    Callable,
    Dict,
    Iterator,
    Literal,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    Union,
    cast,
    overload,
)
from urllib.parse import quote

import requests

from ._agent import user_agent
from ._version import __version__
from .errors import (
    AnalysisFailed,
    AuthenticationError,
    InsufficientCredits,
    NotFound,
    RateLimited,
    SongbrainError,
    WaitTimeout,
)
from .types import (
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
    Song,
    SongCreated,
    SongList,
    SongListItem,
    SongShotPlan,
    ToolList,
    Video,
    VideoList,
    WebhookDeliveryList,
    WebhookTestResult,
)

__all__ = ["Songbrain", "DEFAULT_BASE_URL", "SECTIONS", "FileInput", "Include", "Mode"]

REQUEST_ID_HEADER = "Songbrain-Request-Id"
IDEMPOTENCY_HEADER = "Idempotency-Key"

DEFAULT_BASE_URL = "https://api.songbrain.ai/v1"

#: A local path, raw bytes or an open binary file.
FileInput = Union[str, "os.PathLike[str]", bytes, bytearray, IO[bytes]]
#: Sections to return: "song_dna,shot_plan" or ["song_dna", "shot_plan"].
Include = Union[str, Sequence[str]]

#: The sections a song document has (values for `include`).
SECTIONS: Tuple[str, ...] = ("song_dna", "timeline", "best_moments", "lyrics", "scores", "story", "shot_plan")
_MAX_RETRY_WAIT = 60.0  # never sleep longer than this for one retry
_ERROR_CLASSES = {401: AuthenticationError, 402: InsufficientCredits, 404: NotFound}


def _sniff_extension(head: bytes) -> Optional[str]:
    """Guess the audio format from the first bytes (the API checks the extension against the contents)."""
    if head[:3] == b"ID3":
        return "mp3"
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "wav"
    if head[:4] == b"fLaC":
        return "flac"
    if head[:4] == b"OggS":
        return "ogg"
    if head[:4] == b"FORM" and head[8:12] in (b"AIFF", b"AIFC"):
        return "aiff"
    if head[4:8] == b"ftyp":
        return "m4a"
    if len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0:
        # MPEG sync word: layer bits 00 = AAC (ADTS), otherwise MP3.
        return "aac" if (head[1] & 0x06) == 0 else "mp3"
    return None


def _retry_after_seconds(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(value)
        return max(0.0, when.timestamp() - time.time())
    except (TypeError, ValueError, IndexError):
        return None


def _int_header(value: Optional[str]) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def _rate_limit_from(headers: Mapping[str, str]) -> Optional[RateLimitInfo]:
    limit = _int_header(headers.get("X-RateLimit-Limit"))
    if limit is None:
        return None
    return {
        "limit": limit,
        "remaining": _int_header(headers.get("X-RateLimit-Remaining")),
        "reset": _int_header(headers.get("X-RateLimit-Reset")),
    }


def _join_include(include: Optional[Include]) -> Optional[str]:
    if include is None:
        return None
    if isinstance(include, str):
        return include
    return ",".join(include)


class Songbrain:
    """Client for the Songbrain API (https://api.songbrain.ai/v1).

    Args:
        api_key: Your key (``sb_live_…``). Defaults to the ``SONGBRAIN_API_KEY`` environment variable.
            The example endpoints work without a key.
        base_url: API base URL. Defaults to ``SONGBRAIN_BASE_URL`` or ``https://api.songbrain.ai/v1``.
        timeout: Timeout in seconds for each HTTP request (uploads included).
        max_retries: How often to retry network errors, 429 and 5xx responses, with backoff (default 3).
            Song creation is retried too, because every create sends an ``Idempotency-Key``.
        session: An optional ``requests.Session`` to reuse.

    Every method returns the JSON body of the response as a ``dict``.

    Attributes:
        last_rate_limit: ``{"limit", "remaining", "reset"}`` from the ``X-RateLimit-*`` headers of the
            last response that had them (``None`` before that). ``reset`` is seconds until the window has room.
        last_request_id: The ``Songbrain-Request-Id`` of the last response (``None`` before the first one).
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 60.0,
        max_retries: int = 3,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.api_key: Optional[str] = api_key if api_key is not None else (os.environ.get("SONGBRAIN_API_KEY") or None)
        self.base_url: str = (base_url or os.environ.get("SONGBRAIN_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self._session = session or requests.Session()
        self._own_session = session is None
        self._sleep: Callable[[float], None] = time.sleep
        self.last_rate_limit: Optional[RateLimitInfo] = None
        self.last_request_id: Optional[str] = None

    # ── lifecycle ──────────────────────────────────────────────────────────
    def close(self) -> None:
        """Close the underlying HTTP session (only if the client created it)."""
        if self._own_session:
            self._session.close()

    def __enter__(self) -> "Songbrain":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"Songbrain(base_url={self.base_url!r}, api_key={'set' if self.api_key else 'not set'})"

    # ── songs ──────────────────────────────────────────────────────────────
    @overload
    def analyze(
        self,
        file: Optional[FileInput] = ...,
        *,
        audio_url: Optional[str] = ...,
        title: Optional[str] = ...,
        artist: Optional[str] = ...,
        webhook_url: Optional[str] = ...,
        external_ref: Optional[str] = ...,
        filename: Optional[str] = ...,
        lyrics: Optional[str] = ...,
        mode: Optional[Mode] = ...,
        test: bool = ...,
        idempotency_key: Optional[str] = ...,
        wait: Literal[True] = ...,
        poll_interval: float = ...,
        timeout: float = ...,
    ) -> Song: ...

    @overload
    def analyze(
        self,
        file: Optional[FileInput] = ...,
        *,
        audio_url: Optional[str] = ...,
        title: Optional[str] = ...,
        artist: Optional[str] = ...,
        webhook_url: Optional[str] = ...,
        external_ref: Optional[str] = ...,
        filename: Optional[str] = ...,
        lyrics: Optional[str] = ...,
        mode: Optional[Mode] = ...,
        test: bool = ...,
        idempotency_key: Optional[str] = ...,
        wait: Literal[False],
        poll_interval: float = ...,
        timeout: float = ...,
    ) -> SongCreated: ...

    def analyze(
        self,
        file: Optional[FileInput] = None,
        *,
        audio_url: Optional[str] = None,
        title: Optional[str] = None,
        artist: Optional[str] = None,
        webhook_url: Optional[str] = None,
        external_ref: Optional[str] = None,
        filename: Optional[str] = None,
        lyrics: Optional[str] = None,
        mode: Optional[Mode] = None,
        test: bool = False,
        idempotency_key: Optional[str] = None,
        wait: bool = True,
        poll_interval: float = 5.0,
        timeout: float = 300.0,
    ) -> Union[Song, SongCreated]:
        """Analyse a song from a local file or a public URL.

        Pass exactly one of ``file`` (a path, bytes or an open binary file) or ``audio_url``
        (or neither with ``test=True``). The analysis typically takes 60-90 seconds.

        Args:
            file: Path, bytes or binary file object. MP3, WAV, FLAC, M4A, AAC, OGG or AIFF, up to 100 MB, 30 s to 10 min.
            audio_url: Public http(s) URL of the audio file.
            title: Optional title. Defaults to a cleaned file name.
            artist: Optional artist name.
            webhook_url: Optional public URL that receives ``song.done`` / ``song.failed``.
            external_ref: Optional id of your own, echoed back in responses and webhooks.
            filename: File name sent with an upload. The extension must match the audio format.
                Taken from the path when ``file`` is a path; guessed from the bytes otherwise.
            lyrics: Optional lyrics as plain text (up to 20,000 characters), e.g. from Suno. The analysis
                then uses your exact words on the transcription's timing (``lyrics.source`` becomes
                ``"provided_lyrics"``); words the singer can't be heard on are left out, never guessed.
            mode: ``"full"`` (the API default, 25 credits) = Song DNA + video direction (story, shot plan).
                ``"dna"`` (10 credits) = Song DNA only: song_dna, timeline, best_moments, lyrics and scores,
                no story and no shot plan. Add the direction later with :meth:`add_direction` (15 credits).
                ``None`` sends nothing, so the API uses ``"full"``. A free song covers either mode.
            test: Test mode: free, never charged, no audio needed. The song is ``done`` right away and
                returns the Sugar Rush example analysis with ``livemode: false``. ``song.done`` is still
                sent to ``webhook_url``. Made for CI and integration tests.
            idempotency_key: Sent as ``Idempotency-Key``. A random one (uuid4) is generated per call and
                reused across the client's own retries, so a retried create never makes a second song.
                Pass your own (e.g. your job id) to make retries across processes safe too (24 h window).
            wait: If ``True`` (default), poll until the song is done and return the full document.
                If ``False``, return the 202 body (``{id, status: "processing", eta_sec, billing}``) right away.
            poll_interval: Seconds between status checks while waiting.
            timeout: Seconds to wait in total before raising :class:`~songbrain.WaitTimeout`.

        Raises:
            AnalysisFailed: The analysis failed (paid credits are refunded automatically).
            WaitTimeout: The song was not done within ``timeout``. It keeps processing on the server.
            InsufficientCredits, RateLimited, SongbrainError: The API rejected the request.
        """
        fields = {"title": title, "artist": artist, "webhook_url": webhook_url, "external_ref": external_ref,
                  "lyrics": lyrics, "mode": mode}
        created = self._create("/songs", file, audio_url, filename, fields, test, idempotency_key)

        if not wait:
            return cast(SongCreated, created)
        return self.wait_for(created["id"], poll_interval=poll_interval, timeout=timeout)

    def wait_for(self, song_id: str, *, poll_interval: float = 5.0, timeout: float = 300.0) -> Song:
        """Poll ``GET /songs/{id}`` until the song is done and return the full document.

        Raises:
            AnalysisFailed: The analysis failed.
            WaitTimeout: Not done within ``timeout`` seconds.
        """
        return self._poll(song_id, poll_interval=poll_interval, timeout=timeout)

    @overload
    def add_direction(
        self, song_id: str, *, wait: Literal[True] = ..., poll_interval: float = ..., timeout: float = ...
    ) -> Song: ...

    @overload
    def add_direction(
        self, song_id: str, *, wait: Literal[False], poll_interval: float = ..., timeout: float = ...
    ) -> DirectionCreated: ...

    def add_direction(
        self, song_id: str, *, wait: bool = True, poll_interval: float = 5.0, timeout: float = 300.0
    ) -> Union[Song, DirectionCreated]:
        """Add the video direction (story + shot plan) to a finished ``mode="dna"`` song.

        ``POST /songs/{id}/direction``: 15 credits (never a free song), refunded automatically if it
        fails. No new upload: the story and the beat-synced shot plan are built from the existing
        analysis. Takes about 30-40 seconds; the song is ``processing`` meanwhile and then ``done``
        again with ``mode: "full"``. Test-mode songs (``test_...``) are upgraded right away, for free.

        Args:
            song_id: A finished song analysed with ``mode="dna"``.
            wait: If ``True`` (default), poll until the direction is there and return the full document.
                If ``False``, return the 202 body (``{id, status: "processing", mode: "full", eta_sec, billing}``).
            poll_interval: Seconds between status checks while waiting.
            timeout: Seconds to wait in total before raising :class:`~songbrain.WaitTimeout`.

        Raises:
            AnalysisFailed: The direction could not be built (code ``direction_failed``). The 15 credits
                are refunded and the song stays a ``"dna"`` song.
            InsufficientCredits: 402, fewer than 15 credits.
            SongbrainError: 409 ``direction_included`` (already ``"full"``), ``not_done`` (still processing),
                ``song_failed`` or ``direction_in_progress``; 404 for an unknown or deleted song.
            WaitTimeout: Not done within ``timeout``. The direction keeps building on the server.
        """
        created = self._request("POST", f"/songs/{quote(song_id, safe='')}/direction")
        if not wait:
            return cast(DirectionCreated, created)
        return self._poll(song_id, poll_interval=poll_interval, timeout=timeout, direction=True)

    def _poll(self, song_id: str, *, poll_interval: float, timeout: float, direction: bool = False) -> Song:
        deadline = time.monotonic() + timeout
        interval = max(0.5, float(poll_interval))
        while True:
            doc = self.get_song(song_id)
            status = doc.get("status")
            if status == "done" and direction and doc.get("mode") == "dna":
                # The upgrade failed: the API refunded the credits and set the song back to "dna".
                raise AnalysisFailed(
                    song_id,
                    "direction_failed",
                    "The video direction could not be added. The 15 credits were refunded automatically; "
                    "the Song DNA is unchanged.",
                    cast(Dict[str, Any], doc),
                )
            if status == "done":
                return doc
            if status == "failed":
                err = doc.get("error") or {}
                raise AnalysisFailed(
                    song_id,
                    err.get("code") or "analysis_failed",
                    err.get("message") or "The analysis failed. Paid credits were refunded automatically.",
                    cast(Dict[str, Any], doc),
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise WaitTimeout(song_id, timeout)
            self._sleep(min(interval, remaining))

    def get_song(self, song_id: str, view: Optional[str] = None, include: Optional[Include] = None) -> Song:
        """Get a song. While processing: ``{status: "processing", progress, eta_sec}``. Then the full document.

        Args:
            view: ``"full"`` (default) or ``"summary"`` (drops word timings and beat arrays, about 3x smaller).
            include: Only these sections, e.g. ``["song_dna", "shot_plan"]``. Sections: song_dna, timeline,
                best_moments, lyrics, scores, story, shot_plan.
        """
        params = {"view": view, "include": _join_include(include)}
        return cast(Song, self._request("GET", f"/songs/{quote(song_id, safe='')}", params=params))

    def shot_plan(self, song_id: str) -> SongShotPlan:
        """Get only the story and the shot plan of a song: ``{id, status, song, story, shot_plan}``.

        A ``mode="dna"`` song has no shot plan: the API answers 409 ``no_direction`` (the error body's
        ``direction`` says how to add it). See :meth:`add_direction`.
        """
        return cast(SongShotPlan, self._request("GET", f"/songs/{quote(song_id, safe='')}/shot-plan"))

    def list_songs(self, limit: int = 20, starting_after: Optional[str] = None) -> SongList:
        """One page of your songs, newest first: ``{object: "list", data, has_more, next_cursor}``.

        Args:
            limit: Page size, 1-100.
            starting_after: A song id (usually the previous page's ``next_cursor``); returns the songs after it.
        """
        params = {"limit": limit, "starting_after": starting_after}
        return cast(SongList, self._request("GET", "/songs", params=params))

    def iter_songs(self, page_size: int = 100, starting_after: Optional[str] = None) -> Iterator[SongListItem]:
        """Iterate over all your songs, newest first, fetching pages of ``page_size`` as needed.

            for item in sb.iter_songs():
                print(item["id"], item["status"])
        """
        cursor = starting_after
        while True:
            page = self.list_songs(limit=page_size, starting_after=cursor)
            data = page.get("data") or []
            yield from data
            cursor = page.get("next_cursor") or (data[-1]["id"] if data else None)
            if not page.get("has_more") or not cursor:
                return

    def delete_song(self, song_id: str) -> DeleteResult:
        """Delete a song's audio and analysis now. Raises a 409 ``still_processing`` error while it runs."""
        return cast(DeleteResult, self._request("DELETE", f"/songs/{quote(song_id, safe='')}"))

    # ── single tools (API 2.0) ─────────────────────────────────────────────
    def tools(self) -> ToolList:
        """The single tools with their prices. No key needed."""
        return cast(ToolList, self._request("GET", "/tools"))

    def run_tools(
        self,
        tools: Union[str, Sequence[str]],
        file: Optional[FileInput] = None,
        *,
        audio_url: Optional[str] = None,
        title: Optional[str] = None,
        lyrics: Optional[str] = None,
        webhook_url: Optional[str] = None,
        external_ref: Optional[str] = None,
        filename: Optional[str] = None,
        test: bool = False,
        idempotency_key: Optional[str] = None,
        wait: bool = True,
        poll_interval: float = 3.0,
        timeout: float = 300.0,
    ) -> Run:
        """Run one or more single tools on a song, for 1 to 5 credits each (20 checks a month are free).

            run = sb.run_tools("tempo-key", "song.mp3")
            print(run["results"]["tempo-key"]["tempo_bpm"])

        Args:
            tools: One tool id or several: ``"loudness"``, ``"tempo-key"``, ``"beat-grid"``, ``"best-moments"``,
                ``"lyrics"``, ``"ai-detector"``. See :meth:`tools` for prices.
            lyrics: Your exact words, for the ``lyrics`` tool.
            wait: If ``True`` (default), poll until the run is done. If ``False``, return the 202 body.

        The other arguments work as in :meth:`analyze`. Webhook events: ``run.done`` / ``run.failed``.
        Check ``results[tool]["status"]``: one tool can fail (and is refunded) while the others are fine.
        """
        ids = [t.strip() for t in tools.split(",")] if isinstance(tools, str) else list(tools)
        fields = {"title": title, "lyrics": lyrics, "webhook_url": webhook_url, "external_ref": external_ref}
        created = self._create("/runs", file, audio_url, filename, fields, test, idempotency_key, tools=ids)
        if not wait:
            return cast(Run, created)
        return cast(Run, self._until_done(created, self.get_run, "Run", "get_run", poll_interval, timeout))

    def get_run(self, run_id: str) -> Run:
        """A run: its status, then ``results`` with one entry per tool."""
        return cast(Run, self._request("GET", f"/runs/{quote(run_id, safe='')}"))

    def list_runs(self, limit: int = 20, starting_after: Optional[str] = None) -> RunList:
        """One page of your runs, newest first, without their results."""
        return cast(RunList, self._request("GET", "/runs", params={"limit": limit, "starting_after": starting_after}))

    def delete_run(self, run_id: str) -> DeleteResult:
        """Delete a run, its audio and its results now."""
        return cast(DeleteResult, self._request("DELETE", f"/runs/{quote(run_id, safe='')}"))

    @overload
    def upgrade_run(
        self,
        run_id: str,
        mode: Mode = ...,
        *,
        wait: Literal[True] = ...,
        poll_interval: float = ...,
        timeout: float = ...,
    ) -> Song: ...

    @overload
    def upgrade_run(
        self,
        run_id: str,
        mode: Mode = ...,
        *,
        wait: Literal[False],
        poll_interval: float = ...,
        timeout: float = ...,
    ) -> SongCreated: ...

    def upgrade_run(
        self,
        run_id: str,
        mode: Mode = "full",
        *,
        wait: bool = True,
        poll_interval: float = 5.0,
        timeout: float = 300.0,
    ) -> Union[Song, SongCreated]:
        """Turn a finished run into a full song within 24 hours, without sending the audio again.

        You pay the price of the mode minus what the run cost. The song keeps the run's id.
        """
        created = self._request("POST", f"/runs/{quote(run_id, safe='')}/upgrade", json={"mode": mode})
        if not wait:
            return cast(SongCreated, created)
        return self._poll(created["id"], poll_interval=poll_interval, timeout=timeout)

    # ── lyrics (API 2.0) ───────────────────────────────────────────────────
    def correct_lyrics(
        self, song_id: str, lyrics: str, *, wait: bool = True, poll_interval: float = 5.0, timeout: float = 300.0
    ) -> Union[Song, LyricsUpdate]:
        """Replace the transcribed words of a finished song with the right ones. Free, about a minute.

        Send the whole lyrics, one line per sung line. With ``wait=True`` (default) you get the song with its
        ``lyrics`` section; ``lyrics.update`` says how many words found their place. With ``wait=False``, or on a
        test song (which keeps its example lyrics), you get the 202 body.

        Raises:
            AnalysisFailed: The words don't fit the song (code ``lyrics_failed``). The old lyrics stay.
        """
        created = self._request("PUT", f"/songs/{quote(song_id, safe='')}/lyrics", json={"lyrics": lyrics})
        if not wait or created.get("status") == "done":
            return cast(LyricsUpdate, created)
        deadline = time.monotonic() + timeout
        while True:
            doc = self.get_song(song_id, include="lyrics")
            update = cast(Dict[str, Any], doc.get("lyrics") or {}).get("update") or {}
            if update.get("status") == "done":
                return doc
            if update.get("status") == "failed":
                raise AnalysisFailed(song_id, "lyrics_failed",
                                     update.get("reason") or "The new lyrics could not be placed. The old ones stay.",
                                     cast(Dict[str, Any], doc))
            self._pause(deadline, poll_interval, WaitTimeout(song_id, timeout))

    # ── Video Director (API 2.0) ───────────────────────────────────────────
    def create_director_plan(
        self,
        song_id: str,
        *,
        scope: Optional[Literal["clip", "full_song"]] = None,
        format: Optional[str] = None,
        length_sec: Optional[float] = None,
        start_sec: Optional[float] = None,
        look: Optional[str] = None,
        brief: Optional[str] = None,
        clip_lengths: Optional[Sequence[float]] = None,
        webhook_url: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        wait: bool = True,
        poll_interval: float = 5.0,
        timeout: float = 600.0,
    ) -> DirectorPlan:
        """Write a film plan for a finished song, for image-to-video models. Nothing is rendered.

        25 credits for a clip, 50 for the whole song (``scope="full_song"``). A plan that fails is refunded.

        Args:
            format: ``"9:16"``, ``"16:9"`` … Default 9:16 for a clip, 16:9 for a full song.
            length_sec: Clip only, 15 to 60 (default 45).
            start_sec: Clip only. Default: around the best moment.
            look: ``"live_action"`` (default), ``"anime"`` or your own words.
            brief: What you want to see, up to 1,500 characters.
            clip_lengths: The seconds your video model can render (default ``[5, 10]``). Sets every ``render_sec``.
            wait: If ``True`` (default), poll until the plan is written. If ``False``, return the 202 body.
        """
        body = {"scope": scope, "format": format, "length_sec": length_sec, "start_sec": start_sec, "look": look,
                "brief": brief, "clip_lengths": None if clip_lengths is None else list(clip_lengths),
                "webhook_url": webhook_url}
        created = self._order(f"/songs/{quote(song_id, safe='')}/director-plans", body, idempotency_key)
        if not wait:
            return cast(DirectorPlan, created)
        return cast(DirectorPlan, self._until_done(created, self.get_director_plan, "Film plan", "get_director_plan",
                                                   poll_interval, timeout))

    def get_director_plan(self, plan_id: str) -> DirectorPlan:
        """A film plan: its status, then ``plan``."""
        return cast(DirectorPlan, self._request("GET", f"/director-plans/{quote(plan_id, safe='')}"))

    def list_director_plans(self, song_id: str) -> DirectorPlanList:
        """All film plans of a song, without the plans themselves."""
        return cast(DirectorPlanList, self._request("GET", f"/songs/{quote(song_id, safe='')}/director-plans"))

    # ── finished videos (API 2.0) ──────────────────────────────────────────
    def create_video(
        self,
        song_id: str,
        *,
        max_credits: int,
        rights_confirmed: bool,
        kind: Optional[Literal["reel", "music_video"]] = None,
        look: Optional[Literal["live_action", "anime"]] = None,
        model: Optional[str] = None,
        story: Optional[str] = None,
        intro: Optional[bool] = None,
        outro: Optional[bool] = None,
        webhook_url: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        wait: bool = False,
        poll_interval: float = 20.0,
        timeout: float = 5400.0,
    ) -> Video:
        """Order a finished film of a song: a reel (500 credits) or a music video (2,500, over 4 minutes 3,500).

        This costs real money, so ``max_credits`` and ``rights_confirmed`` have no default. A reel takes about
        15 minutes, a music video 15 to 30, longer when others are waiting. That is why ``wait`` is ``False``
        here: use ``webhook_url`` (``video.done`` / ``video.failed``) or :meth:`get_video`. If the video can't be
        made, the credits come back.

        Args:
            max_credits: The most you want to pay.
            rights_confirmed: Must be ``True``: you hold the rights to use this song in a video.
            kind: ``"reel"`` (default): 9:16, about 45 seconds. ``"music_video"``: the whole song in 16:9.
            look: ``"live_action"`` (default) or ``"anime"``.
            story: Your own idea, up to 600 characters. Leave it out and Songbrain finds one.
            intro, outro: A card with the song's title and artist as you sent them. Off by default.

        Raises:
            SongbrainError: 403 ``copyright_match``, 409 ``price_above_max``, ``video_in_progress``,
                ``lyrics_busy``, ``too_long`` … Nothing is charged then.
        """
        body = {"kind": kind, "look": look, "model": model, "story": story, "intro": intro, "outro": outro,
                "max_credits": max_credits, "rights_confirmed": rights_confirmed, "webhook_url": webhook_url}
        created = self._order(f"/songs/{quote(song_id, safe='')}/videos", body, idempotency_key)
        if not wait:
            return cast(Video, created)
        return cast(Video, self._until_done(created, self.get_video, "Video", "get_video", poll_interval, timeout))

    def get_video(self, video_id: str) -> Video:
        """A video: its status and stage, then ``video`` with links that work for 24 hours."""
        return cast(Video, self._request("GET", f"/videos/{quote(video_id, safe='')}"))

    def list_videos(self, song_id: str) -> VideoList:
        """All videos of a song, without their links."""
        return cast(VideoList, self._request("GET", f"/songs/{quote(song_id, safe='')}/videos"))

    # ── account ────────────────────────────────────────────────────────────
    def account(self) -> Account:
        """Free songs left this month, credit balance and prices (``prices``: full, dna, add_direction)."""
        return cast(Account, self._request("GET", "/account"))

    def pricing(self) -> Pricing:
        """Prices and limits. No key needed."""
        return cast(Pricing, self._request("GET", "/pricing"))

    def status(self) -> Dict[str, Any]:
        """Whether the API, the analysis and the webhooks are up. No key needed."""
        return self._request("GET", "/status")

    # ── webhooks ───────────────────────────────────────────────────────────
    def test_webhook(self, url: str) -> WebhookTestResult:
        """Send a signed ``ping`` event to ``url`` right now.

        Returns ``{delivered, status_code, latency_ms, event_id}``. Use it to check your receiver
        (signature check, 2xx answer) before you start real songs. Signature verification works
        exactly as for ``song.done``.
        """
        return cast(WebhookTestResult, self._request("POST", "/webhooks/test", json={"url": url}))

    def webhook_deliveries(self, limit: int = 20) -> WebhookDeliveryList:
        """The last webhook delivery attempts for your account, newest first.

        Each item: ``{event_id, type, song_id, url, attempt, status_code, delivered, latency_ms, created_at}``.
        """
        return cast(WebhookDeliveryList, self._request("GET", "/webhooks/deliveries", params={"limit": limit}))

    # ── examples (no key) ──────────────────────────────────────────────────
    def examples(self) -> ExampleList:
        """List the example analyses (Songbrain's own songs). No key needed."""
        return cast(ExampleList, self._request("GET", "/examples"))

    def example(
        self,
        example_id: str,
        view: Optional[str] = None,
        include: Optional[Include] = None,
        mode: Optional[Mode] = None,
    ) -> Song:
        """A full example document, in exactly the format of :meth:`get_song`. No key needed.

        ``mode="dna"`` returns what a Song DNA-only song looks like: no story, no shot plan, a ``direction`` offer.
        """
        params = {"view": view, "include": _join_include(include), "mode": mode}
        return cast(Song, self._request("GET", f"/examples/{quote(example_id, safe='')}", params=params))

    def example_shot_plan(self, example_id: str) -> SongShotPlan:
        """An example story and shot plan, in exactly the format of :meth:`shot_plan`. No key needed."""
        return cast(SongShotPlan, self._request("GET", f"/examples/{quote(example_id, safe='')}/shot-plan"))

    # ── internals ──────────────────────────────────────────────────────────
    def _create(
        self,
        path: str,
        file: Optional[FileInput],
        audio_url: Optional[str],
        filename: Optional[str],
        optional: Mapping[str, Optional[str]],
        test: bool,
        idempotency_key: Optional[str],
        tools: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Send a song to ``path``, as JSON (URL, test) or as an upload."""
        if file is not None and audio_url is not None:
            raise ValueError("Pass exactly one of `file` or `audio_url`.")
        if file is None and audio_url is None and not test:
            raise ValueError("Pass exactly one of `file` or `audio_url` (or test=True).")
        fields: Dict[str, str] = {k: v for k, v in optional.items() if v is not None}
        headers = {IDEMPOTENCY_HEADER: idempotency_key or str(uuid.uuid4())}
        if file is None:
            body: Dict[str, Any] = dict(fields)
            if audio_url is not None:
                body = {"audio_url": audio_url, **fields}
            if tools is not None:
                body["tools"] = list(tools)
            if test:
                body["test"] = True
            return self._request("POST", path, json=body, headers=headers)
        if tools is not None:
            fields["tools"] = ",".join(tools)
        if test:
            fields["test"] = "true"
        fh, name, close_after = self._open_upload(file, filename)
        try:
            mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
            return self._request("POST", path, data=fields, files={"file": (name, fh, mime)}, headers=headers)
        finally:
            if close_after:
                fh.close()

    def _order(self, path: str, body: Mapping[str, Any], idempotency_key: Optional[str]) -> Dict[str, Any]:
        clean = {k: v for k, v in body.items() if v is not None}
        return self._request("POST", path, json=clean, headers={IDEMPOTENCY_HEADER: idempotency_key or str(uuid.uuid4())})

    def _until_done(
        self, created: Mapping[str, Any], get: Callable[[str], Any], what: str, getter: str,
        poll_interval: float, timeout: float,
    ) -> Any:
        """Poll a run, film plan or video until it is done."""
        ref = str(created["id"])
        deadline = time.monotonic() + timeout
        while True:
            doc = get(ref)
            if doc.get("status") == "done":
                return doc
            if doc.get("status") == "failed":
                err = doc.get("error") or {}
                raise AnalysisFailed(ref, err.get("code") or "failed",
                                     err.get("message") or f"{what} failed. Paid credits were refunded.", doc)
            self._pause(deadline, poll_interval, WaitTimeout(ref, timeout, what=what, getter=getter))

    def _pause(self, deadline: float, poll_interval: float, late: WaitTimeout) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise late
        self._sleep(min(max(0.5, float(poll_interval)), remaining))

    @staticmethod
    def _open_upload(file: FileInput, filename: Optional[str]) -> Tuple[IO[bytes], str, bool]:
        close_after = False
        if isinstance(file, (bytes, bytearray)):
            fh: IO[bytes] = io.BytesIO(bytes(file))
            source_name = None
        elif isinstance(file, (str, os.PathLike)):
            path = os.fspath(file)
            fh = open(path, "rb")
            close_after = True
            source_name = os.path.basename(path)
        elif hasattr(file, "read"):
            fh = file
            raw_name = getattr(file, "name", None)
            source_name = os.path.basename(raw_name) if isinstance(raw_name, str) else None
        else:
            raise TypeError("`file` must be a path, bytes or a binary file object.")

        name = filename or source_name
        if not name or not os.path.splitext(name)[1]:
            try:
                pos = fh.tell()
                head = fh.read(16)
                fh.seek(pos)
            except (OSError, AttributeError, io.UnsupportedOperation):
                head = b""
            ext = _sniff_extension(head)
            if not ext:
                if close_after:
                    fh.close()
                raise ValueError(
                    "Could not tell the audio format. Pass `filename` with an extension, e.g. filename='song.mp3'."
                )
            name = f"{os.path.splitext(name or 'song')[0]}.{ext}"
        return fh, name, close_after

    def _headers(self) -> Dict[str, str]:
        headers = {"Accept": "application/json", "User-Agent": user_agent(__version__)}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _backoff(self, attempt: int) -> float:
        return min(0.5 * 2.0**attempt, 8.0) + random.uniform(0.0, 0.25)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        json: Optional[Any] = None,
        data: Optional[Mapping[str, str]] = None,
        files: Optional[Dict[str, Tuple[str, IO[bytes], str]]] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> Dict[str, Any]:
        url = self.base_url + path
        clean_params = {k: v for k, v in (params or {}).items() if v is not None} or None
        has_key = bool(headers and headers.get(IDEMPOTENCY_HEADER))
        # A POST with an Idempotency-Key is safe to resend: the API returns the first answer again.
        idempotent = method in ("GET", "HEAD", "DELETE") or has_key
        all_headers = {**self._headers(), **(headers or {})}
        # Remember where each upload starts, so a retry sends the whole file again.
        starts: Dict[str, int] = {}
        for key, (_, fh, _) in (files or {}).items():
            try:
                starts[key] = fh.tell()
            except (OSError, AttributeError, io.UnsupportedOperation):
                pass

        attempt = 0
        while True:
            for key, pos in starts.items():
                files[key][1].seek(pos)  # type: ignore[index]
            try:
                resp = self._session.request(
                    method,
                    url,
                    params=clean_params,
                    json=json,
                    data=data,
                    files=files,
                    headers=all_headers,
                    timeout=self.timeout,
                )
            except (requests.ConnectionError, requests.Timeout) as exc:
                # Only safe to resend if it cannot have created anything, or carries an Idempotency-Key.
                if (idempotent or isinstance(exc, requests.ConnectTimeout)) and attempt < self.max_retries:
                    self._sleep(self._backoff(attempt))
                    attempt += 1
                    continue
                raise SongbrainError(0, "connection_error", str(exc)) from exc

            self._remember(resp)
            if resp.status_code < 400:
                if not resp.content:
                    return {}
                try:
                    return cast(Dict[str, Any], resp.json())
                except ValueError as exc:
                    raise SongbrainError(resp.status_code, "invalid_response", "Response is not JSON.") from exc

            error = self._error_from(resp)
            status = resp.status_code
            # 429 never started any work. For a POST without Idempotency-Key, only retry 5xx
            # that come from the gateway before the request reached the API (502/503).
            in_progress = has_key and status == 409 and error.code == "idempotency_in_progress"
            retryable = status == 429 or in_progress or (status >= 500 and (idempotent or status in (502, 503)))
            if retryable and attempt < self.max_retries:
                wait = error.retry_after if isinstance(error, RateLimited) and error.retry_after is not None else None
                delay = self._backoff(attempt) if wait is None else wait
                if in_progress:
                    delay = max(1.0, delay)
                if delay <= _MAX_RETRY_WAIT:
                    self._sleep(delay)
                    attempt += 1
                    continue
            raise error

    def _remember(self, resp: requests.Response) -> None:
        self.last_request_id = resp.headers.get(REQUEST_ID_HEADER) or None
        info = _rate_limit_from(resp.headers)
        if info is not None:
            self.last_rate_limit = info

    @staticmethod
    def _error_from(resp: requests.Response) -> SongbrainError:
        status = resp.status_code
        body: Optional[Dict[str, Any]] = None
        request_id = resp.headers.get(REQUEST_ID_HEADER) or None
        code = f"http_{status}"
        message = (resp.text or resp.reason or "").strip()[:500] or f"HTTP {status}"
        try:
            parsed = resp.json()
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            body = parsed
            err = parsed.get("error")
            if isinstance(err, dict):
                code = str(err.get("code") or code)
                message = str(err.get("message") or message)
                request_id = str(err.get("request_id") or "") or request_id
            elif "detail" in parsed:  # request validation (422), older API versions
                code = "validation_error"
                message = str(parsed["detail"])
        if status == 429:
            retry_after = _retry_after_seconds(resp.headers.get("Retry-After"))
            return RateLimited(status, code, message, body, retry_after, request_id=request_id)
        cls = _ERROR_CLASSES.get(status, SongbrainError)
        return cls(status, code, message, body, request_id=request_id)
