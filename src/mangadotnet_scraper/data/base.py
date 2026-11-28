from abc import abstractmethod
from collections.abc import Iterator
from contextlib import AbstractContextManager
from typing import TYPE_CHECKING, Literal, Self, override

if TYPE_CHECKING:
    from .entities import SourceEntry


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
