import json
import re
from collections.abc import AsyncGenerator, Sequence
from typing import Literal, ReadOnly, TypedDict, cast, override

from aiohttp import FormData
from bs4 import BeautifulSoup, Tag

from mangadotnet_scraper.network import retryable_client_method
from mangadotnet_scraper.sources import (
    BaseSourceProvider,
    Chapter,
    ImageRequest,
    Manga,
    Page,
    SourceProvider,
)
from mangadotnet_scraper.utilities import (
    clean_alt_titles,
    clean_string,
    dict_get_recursive,
)


class NextChapterResponse(TypedDict):
    success: ReadOnly[Literal["true"]]
    data: ReadOnly[NextChapterResponseData]


class NextChapterResponseData(TypedDict):
    html: ReadOnly[str]


class RinkoComicsSourceProvider(BaseSourceProvider):
    GROUP = "Rinko Comics"

    def __init__(self, **kwargs) -> None:
        super().__init__(
            source_id="en.rinko_comics",
            name="Rinko Comics",
            version=1,
            languages=["en"],
            base_url="https://rinkocomics.com",
            **kwargs,
        )

    @override
    async def _on_get_manga_list(self) -> AsyncGenerator[Manga]:
        page = 1
        has_next_page = True

        while has_next_page:
            html = await self.get_html(f"/comic/page/{page}/")
            soup = BeautifulSoup(html, "html.parser")

            def find_title(tag: Tag) -> bool:
                return (
                    tag.name == "a"
                    and re.search("/comic/", cast(str, tag.get("href", ""))) is not None
                    and tag.find_parent("li", {"class": "min-w-0"}) is not None
                )

            def find_title_name(tag: Tag) -> bool:
                return tag.name == "span" and "md:text-sm" in tag.get_attribute_list(
                    "class"
                )

            elements = soup.find_all(find_title)

            for element in elements:
                link = cast(str | None, element.get("href"))

                if link is None:
                    continue

                title_element = element.find(find_title_name)

                if title_element is None:
                    continue

                title = title_element.get_text(strip=True)

                series_id = None
                series_html = await self.get_html(link)
                series_soup = BeautifulSoup(series_html, "html.parser")

                body = series_soup.find("body")

                if body is None:
                    continue

                body_classes = body.get_attribute_list("class")

                for body_class in body_classes:
                    if body_class.startswith("postid-"):
                        series_id = body_class[7:]
                        break

                if series_id is None:
                    continue

                yield Manga(
                    clean_string(series_id),
                    clean_string(title),
                    clean_string(link),
                )

            def has_next_page(tag: Tag) -> bool:
                return (
                    tag.name == "a"
                    and "next" in tag.get_attribute_list("class")
                    and "page-numbers" in tag.get_attribute_list("class")
                )

            page_element = soup.find(has_next_page)
            has_next_page = page_element is not None
            page += 1

    @override
    async def _on_get_manga_update(
        self,
        manga: Manga,
        need_details: bool = True,
        need_chapters: bool = True,
    ) -> Manga:
        html = await self.get_html(manga.link)
        soup = BeautifulSoup(html, "html.parser")
        new_manga = manga.copy()

        if need_details:
            title_element = soup.find("h1")
            new_manga.title = clean_string(
                title_element.get_text() if title_element else manga.title
            )

            alt_titles_element = soup.find(
                "p", attrs={"class": "m-0 text-xs leading-relaxed text-subtle"}
            )
            new_manga.alt_titles = clean_alt_titles(
                (alt_titles_element.get_text()[14:]) if alt_titles_element else None
            )

        if need_chapters:
            nonce_element = soup.find("script", {"id": "comicworld-loadmore-js-extra"})
            nonce = None

            if nonce_element is not None:
                nonce = nonce_element.get_text(strip=True)
                nonce = nonce[nonce.find("{") : nonce.rfind("}") + 1]
                nonce = json.loads(nonce)
                nonce = dict_get_recursive(nonce, "nonce")

                chapters = []

                @retryable_client_method
                async def load_next_chapters(
                    nonce: str, offset: int
                ) -> NextChapterResponse:
                    async with await self.client.post(
                        "/wp-admin/admin-ajax.php",
                        data=FormData(
                            {
                                "action": "load_more_chapters",
                                "nonce": nonce,
                                "comic_id": manga.id,
                                "offset": str(offset),
                                "order": "desc",
                                "ui": "v2",
                            },
                            default_to_multipart=True,
                        ),
                    ) as response:
                        await response.raise_for_status()
                        return await response.json(encoding="utf-8")

                def find_free_chapters(tag: Tag) -> bool:
                    return (
                        tag.name == "a"
                        and "chapter-item" in tag.get_attribute_list("class")
                        and "is-locked" not in tag.get_attribute_list("class")
                    )

                def find_chapter_title(tag: Tag) -> bool:
                    return tag.name == "span" and "text-text" in tag.get_attribute_list(
                        "class"
                    )

                async def add_chapters(html: str) -> None:
                    soup = BeautifulSoup(html, "html.parser")
                    chapter_elements = soup.find_all(find_free_chapters)

                    for chapter_element in chapter_elements:
                        chapter_title = chapter_element.find(find_chapter_title)
                        chapter_title = (
                            chapter_title.get_text(strip=True)
                            if chapter_title
                            else None
                        )

                        if chapter_title is None:
                            continue

                        title_match = re.search(
                            "Chapter (\\d+\\.\\d+|\\d+)", chapter_title
                        )

                        if title_match:
                            chapter_number = float(title_match[1])
                        else:
                            continue

                        chapter_link = cast(str | None, chapter_element.get("href"))

                        if chapter_link is None:
                            continue

                        chapter_id = None
                        chapter_html = await self.get_html(chapter_link)
                        chapter_soup = BeautifulSoup(chapter_html, "html.parser")

                        body = chapter_soup.find("body")

                        if body is None:
                            continue

                        body_classes = body.get_attribute_list("class")

                        for body_class in body_classes:
                            if body_class.startswith("postid-"):
                                chapter_id = body_class[7:]
                                break

                        if chapter_id is None:
                            continue

                        chapters.append(
                            Chapter(
                                id=chapter_id,
                                language="en",
                                group=self.GROUP,
                                type="chapter",
                                volume_number=None,
                                chapter_number=chapter_number,
                                title=f"Chapter {chapter_number:.1f}".removesuffix(
                                    ".0"
                                ),
                                link=chapter_link,
                            )
                        )

                await add_chapters(html)

                offset = 20

                while True:
                    if nonce is None:
                        break

                    json_chapters = await load_next_chapters(nonce, offset)
                    inner_html = dict_get_recursive(json_chapters, "data", "html")

                    if inner_html is None or inner_html == "":
                        break

                    await add_chapters(inner_html)

                    offset += 20

                new_manga.chapters = chapters

        return new_manga

    @override
    async def _on_get_page_list(
        self,
        manga: Manga,
        chapter: Chapter,
    ) -> Sequence[Page]:
        html = await self.get_html(chapter.link)
        soup = BeautifulSoup(html, "html.parser")

        cw_pages = soup.find("script", {"id": "cwPages"})

        if cw_pages is None:
            return []

        images = []

        async with await self.browser.get_shared_context_page() as page:
            links = await page.evaluate(f"""
            (() => {{
                var raw = atob("{cw_pages.get_text(strip=True)}");
                var out = new Uint8Array(Math.max(0, raw.length - 16));
                for (var i = 0; i < out.length; i++) out[i] = raw.charCodeAt(i + 16) ^ raw.charCodeAt(i % 16);
                return JSON.parse(new TextDecoder().decode(out));
            }})()
            """)

            if not isinstance(links, Sequence):
                return []

            for page, link in enumerate(links):
                images.append(Page(page=page, link=link))

        return images

    @override
    def _on_get_image_request(self, page: Page) -> ImageRequest:
        return ImageRequest(
            url=page.link,
            headers={"Referer": f"{self.base_url}/"},
        )


SourceProvider.register_source(RinkoComicsSourceProvider)
