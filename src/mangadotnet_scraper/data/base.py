from abc import abstractmethod
from collections.abc import Iterator, Mapping, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from typing import Any, Literal, Self, cast, override

from mangadotnet_scraper.sources import Chapter, Manga


@dataclass
class SourceEntry:
    rowid: int
    source_id: str
    manga_id: str
    title: str
    link: str
    alt_titles: Sequence[str] = field(default_factory=list)
    mangabaka_id: int | None = None
    mangadot_id: int | None = None
    manual_mapping_override: bool = False
    skip_upload: bool = False
    chapters: Sequence[SourceEntryChapter] = field(default_factory=list)

    def to_manga(self) -> Manga:
        return Manga(
            id=self.manga_id,
            title=self.title,
            link=self.link,
            alt_titles=self.alt_titles,
            chapters=[chapter.to_chapter() for chapter in self.chapters],
        )

    def get_chapter(self, target_chapter: Chapter) -> SourceEntryChapter:
        for chapter in self.chapters:
            if (
                chapter.language == target_chapter.language
                and chapter.group == target_chapter.group
                and (
                    chapter.type == "chapter"
                    and chapter.chapter_number == target_chapter.chapter_number
                )
                or (
                    chapter.type == "volume"
                    and chapter.volume_number == target_chapter.volume_number
                )
            ):
                return chapter

        return SourceEntryChapter(
            id=target_chapter.id,
            language=target_chapter.language,
            group=target_chapter.group,
            type=target_chapter.type,
            volume_number=target_chapter.volume_number,
            chapter_number=target_chapter.chapter_number,
            title=target_chapter.title,
            link=target_chapter.link,
        )


@dataclass
class SourceEntryChapter:
    id: str
    language: str
    group: str
    type: Literal["chapter", "volume"]
    volume_number: float | None
    chapter_number: float | None
    title: str
    link: str
    is_uploaded: bool = False
    skip_upload: bool = False
    override_language: str | None = None
    override_group: str | None = None
    override_type: Literal["chapter", "volume"] | None = None
    override_volume_number: float | None = None
    override_chapter_number: float | None = None
    override_title: str | None = None

    @staticmethod
    def from_dict(mapping: Mapping[str, Any]) -> SourceEntryChapter:
        return SourceEntryChapter(
            id=cast(str, mapping.get("id")),
            language=cast(str, mapping.get("language")),
            group=cast(str, mapping.get("group")),
            type=cast(Literal["chapter", "volume"], mapping.get("type")),
            volume_number=mapping.get("volume_number"),
            chapter_number=mapping.get("chapter_number"),
            title=cast(str, mapping.get("title")),
            link=cast(str, mapping.get("link")),
            is_uploaded=mapping.get("is_uploaded", False),
            skip_upload=mapping.get("skip_upload", False),
            override_language=mapping.get("override_language"),
            override_group=mapping.get("override_group"),
            override_type=mapping.get("override_type"),
            override_volume_number=mapping.get("override_volume_number"),
            override_chapter_number=mapping.get("override_chapter_number"),
            override_title=mapping.get("override_title"),
        )

    def to_dict(self) -> Mapping[str, Any]:
        return {
            "id": self.id,
            "language": self.language,
            "group": self.group,
            "type": self.type,
            "volume_number": self.volume_number,
            "chapter_number": self.chapter_number,
            "title": self.title,
            "link": self.link,
            "is_uploaded": self.is_uploaded,
            "skip_upload": self.skip_upload,
            "override_language": self.override_language,
            "override_group": self.override_group,
            "override_type": self.override_type,
            "override_volume_number": self.override_volume_number,
            "override_chapter_number": self.override_chapter_number,
            "override_title": self.override_title,
        }

    def to_chapter(self) -> Chapter:
        return Chapter(
            id=self.id,
            language=self.language,
            group=self.group,
            type=self.type,
            volume_number=self.volume_number,
            chapter_number=self.chapter_number,
            title=self.title,
            link=self.link,
        )


class Data(AbstractContextManager):
    @override
    def __enter__(self) -> Self:
        self.initialize()
        return self

    @override
    def __exit__(self, *args) -> None:
        self.close()

    def initialize(self) -> None:
        pass

    def close(self) -> None:
        pass

    @abstractmethod
    def has_source_entry(self, source_id: str, manga_id: str, link: str) -> bool:
        """
        Find if the manga series exists in source_id.
        """

    @abstractmethod
    def add_source_entry(
        self, source_id: str, manga_id: str, title: str, link: str
    ) -> bool:
        """
        Add a new manga series into source_id. Duplicate manga_id will be rejected.
        """

    @abstractmethod
    def delete_source_entry(self, id: int) -> None:
        """
        Remove a manga series from the entry.
        """

    @abstractmethod
    def get_source_entry(self, rowid: int) -> SourceEntry:
        """
        Get source entry by rowid.
        """

    @abstractmethod
    def get_source_entries(
        self,
        source_id: str,
        order_by: Literal["rowid", "title"] = "rowid",
    ) -> Iterator[SourceEntry]:
        """
        Get all source entries by source id.
        """

    @abstractmethod
    def update_source_entry(self, entry: SourceEntry) -> None:
        """
        Update a source entry.
        """
