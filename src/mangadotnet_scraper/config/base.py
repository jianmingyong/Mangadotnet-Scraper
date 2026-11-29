from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any


class Config(ABC):
    @property
    def mangadot_user_token(self) -> str | None:
        return self.get_config("mangadot_user_token")

    @mangadot_user_token.setter
    def mangadot_user_token(self, value: str | None) -> str | None:
        return self.set_config("mangadot_user_token", value)

    @property
    def fetch_concurrency(self) -> int:
        return self.get_config("fetch_concurrency", 12)

    @fetch_concurrency.setter
    def fetch_concurrency(self, value: int) -> None:
        self.set_config("fetch_concurrency", value)

    @property
    def download_concurrency(self) -> int:
        return self.get_config("download_concurrency", 12)

    @download_concurrency.setter
    def download_concurrency(self, value: int) -> None:
        return self.set_config("download_concurrency", value)

    @property
    def upload_concurrency(self) -> int:
        return self.get_config("upload_concurrency", 10)

    @upload_concurrency.setter
    def upload_concurrency(self, value: int) -> None:
        return self.set_config("upload_concurrency", value)

    @property
    def upload_chunk_size(self) -> int:
        return self.get_config("upload_chunk_size", 4 * 1024 * 1024)

    @upload_chunk_size.setter
    def upload_chunk_size(self, value: int) -> None:
        return self.set_config("upload_chunk_size", value)

    @property
    def upload_verify_duration(self) -> int:
        return self.get_config("upload_verify_duration", 60)

    @upload_verify_duration.setter
    def upload_verify_duration(self, value: int) -> None:
        return self.set_config("upload_verify_duration", value)

    @property
    def enabled_sources(self) -> Sequence[str]:
        return self.get_config("enabled_sources", [])

    @enabled_sources.setter
    def enabled_sources(self, value: Sequence[str]) -> None:
        self.set_config("enabled_sources", value)

    @abstractmethod
    def load(self) -> None: ...

    @abstractmethod
    def save(self) -> None: ...

    @abstractmethod
    def get_config(self, key: str, default: Any = None) -> Any: ...

    @abstractmethod
    def set_config(self, key: str, value: Any) -> None: ...

    def get_source_config(self, source_id: str) -> Mapping[str, Any]:
        return self.get_config(f"sources:{source_id}", {})

    def set_source_config(self, source_id: str, value: Mapping[str, Any]) -> None:
        self.set_config(f"sources:{source_id}", value)
