import json
from asyncio import sleep
from base64 import b64encode
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from math import floor
from typing import (
    IO,
    Any,
    Final,
    Literal,
    NotRequired,
    ReadOnly,
    Self,
    TypedDict,
    override,
)

from aiohttp import (
    ClientHandlerType,
    ClientRequest,
    ClientResponse,
    FormData,
)
from aiohttp.hdrs import AUTHORIZATION

from mangadotnet_scraper.camoufox_utils import (
    Browser,
)
from mangadotnet_scraper.config import Config
from mangadotnet_scraper.network import (
    HttpClient,
    HttpResponseError,
    create_http_client,
    retryable_client_method,
)
from mangadotnet_scraper.network.providers.aiohttp import (
    CloudflareMiddleware,
    Middleware,
    RateLimitedMiddleware,
    ServerRateLimitMiddleware,
    UserRateLimitMiddleware,
)
from mangadotnet_scraper.utilities import dict_get_recursive


class MangaDotResponseError(TypedDict):
    success: NotRequired[ReadOnly[Literal[False]]]
    error: ReadOnly[str]


class MangaDotProfile(TypedDict):
    profile: ReadOnly[MangaDotProfileData]


class MangaDotProfileData(TypedDict):
    username: ReadOnly[str]
    email: ReadOnly[str]


class MangaDotSearch(TypedDict):
    manga_list: ReadOnly[Sequence[MangaDotSearchMangaList]]


class MangaDotSearchMangaList(TypedDict):
    id: ReadOnly[int]
    title: ReadOnly[str]


class MangaDotMangaEntry(TypedDict):
    manga: ReadOnly[MangaDotMangaEntryData]


class MangaDotMangaEntryData(TypedDict):
    id: ReadOnly[int]
    title: ReadOnly[str]
    alt_titles: ReadOnly[Sequence[str]]
    mangabaka_id: ReadOnly[int | None]


class MangaDotChapterList(TypedDict):
    id: ReadOnly[int]
    chapter_number: ReadOnly[float | None]
    volume_number: ReadOnly[float | None]
    language: ReadOnly[str]
    groups: ReadOnly[Sequence[MangaDotChapterListGroup]]


class MangaDotChapterListGroup(TypedDict):
    id: ReadOnly[int]
    name: ReadOnly[str]
    slug: ReadOnly[str]
    is_scanlator: ReadOnly[bool]


class MangaDotVolumeList(TypedDict):
    id: ReadOnly[int]
    volume_number: ReadOnly[float]
    language: ReadOnly[str]
    groups: ReadOnly[Sequence[MangaDotChapterListGroup]]


class MangaDotGroupList(TypedDict):
    groups: ReadOnly[Sequence[MangaDotGroupListData]]


class MangaDotGroupListData(TypedDict):
    id: ReadOnly[int]
    name: ReadOnly[str]


class MangaDotFetchMangaBakaError(MangaDotResponseError):
    duplicate: ReadOnly[MangaDotFetchMangaBakaDuplicate]


class MangaDotFetchMangaBakaDuplicate(TypedDict):
    id: ReadOnly[int]
    title: ReadOnly[str]


class MangaDotFetchMangaBaka(TypedDict):
    success: ReadOnly[Literal[True]]
    data: ReadOnly[MangaDotFetchMangaBakaData]


class MangaDotFetchMangaBakaData(TypedDict):
    title: ReadOnly[str]
    description: ReadOnly[str]
    status: ReadOnly[str]
    hiatus: ReadOnly[str]
    country_of_origin: ReadOnly[str]
    genres: ReadOnly[Sequence[str]]
    alt_titles: ReadOnly[Sequence[str]]
    authors: ReadOnly[str]
    artists: ReadOnly[str]
    year: ReadOnly[int]
    content_rating: ReadOnly[str]
    rating: ReadOnly[float | None]
    tags: ReadOnly[Sequence[str]]
    anilist_id: ReadOnly[int | None]
    mangaupdates_id: ReadOnly[str | None]
    mangabaka_id: ReadOnly[int]
    cover_url: ReadOnly[str | None]
    banner_url: ReadOnly[str | None]
    source_url: ReadOnly[str]


class MangaDotCreateFromMangaBakaResponse(TypedDict):
    manga: ReadOnly[MangaDotCreateFromMangaBakaResponseManga]


class MangaDotCreateFromMangaBakaResponseManga(TypedDict):
    id: ReadOnly[int]
    title: ReadOnly[str]


class MangaDotBatchInitResponse(TypedDict):
    success: ReadOnly[Literal[True]]
    batch_id: ReadOnly[str]


class MangaDotBatchCompleteResponse(TypedDict):
    success: ReadOnly[Literal[True]]


@dataclass(frozen=True)
class MangaDotTusCapabilities:
    supported_versions: Sequence[str]
    max_file_size: int
    supported_extensions: Sequence[str]


@dataclass(frozen=True)
class MangaDotTusUploadMetadata:
    manga_id: int
    chapter_number: float | None
    volume_number: float | None
    language: str
    chapter_title: str | None
    group_ids: list[int] | None
    scanlator_name: str | None
    upload_type: Literal["chapter", "volume"] | None
    batch_id: str | None
    stitch_spreads: bool | None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {}

        result["manga_id"] = self.manga_id
        result["language"] = self.language

        if self.chapter_number is not None:
            result["chapter_number"] = self.chapter_number

        if self.volume_number is not None:
            result["volume_number"] = self.volume_number

        if self.chapter_title is not None:
            result["chapter_title"] = self.chapter_title

        if self.group_ids is not None:
            result["group_ids"] = self.group_ids

        if self.scanlator_name is not None:
            result["scanlator_name"] = self.scanlator_name

        if self.upload_type is not None:
            result["upload_type"] = self.upload_type

        if self.batch_id is not None:
            result["batch_id"] = self.batch_id

        if self.stitch_spreads is not None:
            result["stitch_spreads"] = self.stitch_spreads

        return result


class MangaDotUploadedMangaList(TypedDict):
    total: ReadOnly[int]
    uploads: ReadOnly[Sequence[MangaDotUploadedMangaListUpload]]
    pagination: ReadOnly[MangaDotUploadedMangaListPagination]


class MangaDotUploadedMangaListUpload(TypedDict):
    id: ReadOnly[int]
    manga_id: ReadOnly[int]
    status: ReadOnly[Literal["pending", "approved", "rejected"]]
    chapter_number: ReadOnly[float | None]
    volume_number: ReadOnly[float | None]
    chapter_title: ReadOnly[str | None]
    language: ReadOnly[str]
    scanlator_name: ReadOnly[str | None]
    type: ReadOnly[Literal["chapter", "volume"]]
    groups: ReadOnly[Sequence[MangaDotUploadedMangaListUploadGroup]]


class MangaDotUploadedMangaListUploadGroup(TypedDict):
    id: ReadOnly[int]
    name: ReadOnly[str]


class MangaDotUploadedMangaListPagination(TypedDict):
    page: ReadOnly[int]
    per_page: ReadOnly[int]
    total: ReadOnly[int]
    total_pages: ReadOnly[int]


class MangaDotLoginMiddleware(Middleware):
    _config: Final[Config]

    def __init__(self, config: Config) -> None:
        self._config = config

    async def __call__(
        self, request: ClientRequest, handler: ClientHandlerType
    ) -> ClientResponse:
        if self._config.mangadot_user_token is not None:
            request.headers.update(
                {AUTHORIZATION: f"Bearer {self._config.mangadot_user_token}"}
            )

        return await handler(request)


class MangaDotApi(AbstractAsyncContextManager):
    _BASE_URL = "https://mangadot.net"
    _TUS_VERSION = "1.0.0"
    _TUS_MAX_UPLOAD_SIZE = 900 * 1024 * 1024

    _NON_RESUMABLE_ERROR: Final[Sequence[int]] = [
        400,
        401,
        403,
        404,
        409,
        413,
        422,
    ]

    _config: Final[Config]
    _client: Final[HttpClient]

    @staticmethod
    def _parse_metadata(metadata: dict[str, Any]) -> str:
        data = []

        for key, value in metadata.items():
            if value is None:
                continue

            if isinstance(value, list):
                data.append(
                    f"{key} {b64encode(bytes(json.dumps(value), 'utf-8')).decode()}"
                )
            elif isinstance(value, bool):
                data.append(
                    f"{key} {b64encode(bytes('1' if value else '0', 'utf-8')).decode()}"
                )
            else:
                data.append(f"{key} {b64encode(bytes(f'{value}', 'utf-8')).decode()}")

        return ",".join(data)

    def __init__(self, config: Config, browser: Browser) -> None:
        self._config = config
        self._client = create_http_client(
            browser,
            self._BASE_URL,
            middlewares=[
                UserRateLimitMiddleware(),
                ServerRateLimitMiddleware(),
                RateLimitedMiddleware(),
                MangaDotLoginMiddleware(config),
                CloudflareMiddleware(browser),
            ],
        )

    @override
    async def __aenter__(self) -> Self:
        return self

    @override
    async def __aexit__(self, *args) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.close()

    async def logout(self) -> None:
        self._config.mangadot_user_token = None

    @retryable_client_method
    async def get_user_profile(self) -> MangaDotProfile:
        async with await self._client.get("/api/profile") as response:
            await response.raise_for_status()
            return await response.json()

    @retryable_client_method
    async def search_title(self, title: str) -> MangaDotSearch:
        async with await self._client.get(
            "/api/search",
            {"search": title, "sortBy": "relevance", "limit": 10},
        ) as response:
            await response.raise_for_status()
            return await response.json()

    @retryable_client_method
    async def get_entry_by_id(self, mangadotnet_id: int) -> MangaDotMangaEntry:
        async with await self._client.get(f"/api/manga/{mangadotnet_id}") as response:
            await response.raise_for_status()
            return await response.json()

    async def get_id_by_title(self, titles: str | Iterable[str]) -> int | None:
        if isinstance(titles, str):
            titles = [titles]

        matches = []

        for title in titles:
            json = await self.search_title(title)

            for manga in json.get("manga_list", []):
                manga_id = manga.get("id")

                if manga_id is None:
                    continue

                manga_entry = await self.get_entry_by_id(manga_id)
                target_manga = manga_entry.get("manga")

                if target_manga is None:
                    continue

                match_base = title.casefold()

                for match_target in [
                    target_manga.get("title"),
                    *target_manga.get("alt_titles", []),
                ]:
                    match_target = match_target.casefold()

                    if len(match_target) > 20 and match_target.startswith(
                        match_base[: floor(len(match_base) * 0.9)]
                    ):
                        id = target_manga.get("id")

                        if id is None:
                            continue

                        matches.append(id)
                        break

                    if match_base == match_target:
                        id = target_manga.get("id")

                        if id is None:
                            continue

                        matches.append(id)
                        break

        if len(matches) == 0:
            return None

        count = Counter(matches)
        common = count.most_common()

        common_id = None
        max_freq = 0
        duplicate = False

        for match_id, freq in common:
            if freq > max_freq:
                max_freq = freq
                common_id = match_id
                continue

            if freq == max_freq:
                duplicate = True
                break

        if duplicate:
            return None

        return common_id

    @retryable_client_method
    async def get_chapters_by_id(self, id: int) -> Sequence[MangaDotChapterList]:
        async with await self._client.get(f"/api/manga/{id}/chapters/list") as response:
            await response.raise_for_status()
            return await response.json()

    @retryable_client_method
    async def get_volumes_by_id(self, id: int) -> Sequence[MangaDotVolumeList]:
        async with await self._client.get(f"/api/manga/{id}/volumes") as response:
            await response.raise_for_status()
            return await response.json()

    @retryable_client_method
    async def get_id_from_mangabaka_id(self, mangabaka_id: int) -> int | None:
        async with await self._client.post(
            "/api/manga/fetch-mangabaka",
            json={"url": f"https://mangabaka.org/{mangabaka_id}"},
            headers={"Origin": self._BASE_URL},
        ) as response:
            if response.status == 409:
                json: MangaDotFetchMangaBaka = await response.json()
                return dict_get_recursive(json, "existing", "id")
            else:
                await response.raise_for_status()
                return None

    @retryable_client_method
    async def get_group_ids(self, name: str) -> MangaDotGroupList:
        async with await self._client.get(
            "/api/groups/lookup", params={"q": name, "limit": 10}
        ) as response:
            await response.raise_for_status()
            return await response.json()

    @retryable_client_method
    async def get_tus_capabilities(self) -> MangaDotTusCapabilities:
        async with await self._client.options(
            "/api/tus", headers={"Origin": self._BASE_URL}
        ) as response:
            await response.raise_for_status()
            return MangaDotTusCapabilities(
                response.headers.get("Tus-Version", self._TUS_VERSION).split(","),
                int(response.headers.get("Tus-Max-Size", self._TUS_MAX_UPLOAD_SIZE)),
                response.headers.get("Tus-Extension", "creation,expiration").split(","),
            )

    @retryable_client_method
    async def prepare_upload(
        self, file_size: int, metadata: MangaDotTusUploadMetadata
    ) -> str:
        async with await self._client.post(
            "/api/tus/",
            headers={
                "Origin": self._BASE_URL,
                "Tus-Resumable": self._TUS_VERSION,
                "Upload-Length": f"{file_size:d}",
                "Upload-Metadata": self._parse_metadata(metadata.to_dict()),
            },
        ) as response:
            await response.raise_for_status()
            return response.headers.get("Location", "")

    @retryable_client_method
    async def get_upload_offset(self, location: str) -> int:
        async with await self._client.head(
            location, headers={"Tus-Resumable": self._TUS_VERSION}
        ) as response:
            await response.raise_for_status()
            return int(response.headers.get("Upload-Offset", 0))

    async def upload_file(
        self,
        location: str,
        file: IO[bytes],
        progress: Callable[[int], None],
        max_retry: int = 5,
    ) -> bool:
        offset = await self.get_upload_offset(location)
        need_new_offset = False
        retry = 0
        retry_duration = 5

        while True:
            try:
                if retry > max_retry:
                    return False

                if need_new_offset:
                    offset = await self.get_upload_offset(location)
                    need_new_offset = False

                file.seek(offset)

                data = file.read(self._config.upload_chunk_size)

                if len(data) == 0:
                    break

                async with await self._client.patch(
                    location,
                    headers={
                        "Origin": self._BASE_URL,
                        "Content-Type": "application/offset+octet-stream",
                        "Tus-Resumable": self._TUS_VERSION,
                        "Upload-Offset": f"{offset}",
                    },
                    data=data,
                ) as response:
                    await response.raise_for_status()

                    offset = int(response.headers.get("Upload-Offset", 0))
                    progress(offset)

                    retry = 0
                    retry_duration = 5
            except OSError:
                # Client got disconnected and needed time to recover.
                await sleep(retry_duration)
                retry += 1
                retry_duration *= 2
            except HttpResponseError as error:
                if error.status in self._NON_RESUMABLE_ERROR:
                    raise
                else:
                    # Some error occured but we can probably resume
                    await sleep(retry_duration)
                    retry += 1
                    retry_duration *= 2
            except KeyboardInterrupt, SystemExit:
                return False

        return True

    @retryable_client_method
    async def get_uploaded_manga(self, mangadot_id: int) -> MangaDotUploadedMangaList:
        async with await self._client.get(
            "/api/uploads/mine",
            params={
                "manga_id": mangadot_id,
                "limit": 100,
                "page": 1,
                "sort": "date_desc",
            },
        ) as response:
            await response.raise_for_status()
            return await response.json()

    async def create_from_mangabaka(self, mangabaka_id: int) -> int | None:
        @retryable_client_method
        async def fetch_mangabaka(id: int) -> MangaDotFetchMangaBaka:
            async with await self._client.post(
                "/api/manga/fetch-mangabaka",
                json={"url": f"https://mangabaka.org/manga/{id}"},
                headers={"Origin": self._BASE_URL},
            ) as response:
                await response.raise_for_status()
                return await response.json()

        mb_json = await fetch_mangabaka(mangabaka_id)

        parse_able_keys = [
            "title",
            "description",
            "status",
            "country_of_origin",
            "genres",
            "alt_titles",
            "authors",
            "artists",
            "anilist_id",
            "mangaupdates_id",
            "mangabaka_id",
            "cover_url",
            "banner_url",
            "source_url",
            "cover_file",
            "banner_file",
        ]

        def parse_json(data: MangaDotFetchMangaBakaData) -> dict[str, str]:
            result = {}

            for key, value in data.items():
                if value is None:
                    continue

                if key not in parse_able_keys:
                    continue

                if isinstance(value, str):
                    result[key] = value
                else:
                    result[key] = json.dumps(value, ensure_ascii=False)

            return result

        @retryable_client_method
        async def create_entry(
            json: MangaDotFetchMangaBakaData,
        ) -> MangaDotCreateFromMangaBakaResponse:
            form_data = FormData(parse_json(json), default_to_multipart=True)
            async with await self._client.post(
                "/api/manga/create-from-mangabaka",
                data=form_data,
                headers={"Origin": self._BASE_URL},
            ) as response:
                await response.raise_for_status()
                return await response.json()

        entry = await create_entry(dict_get_recursive(mb_json, "data"))
        return dict_get_recursive(entry, "manga", "id")
