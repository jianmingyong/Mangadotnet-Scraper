from typing import override

from mangadotnet_scraper.sources import (
    SourceProvider,
)
from mangadotnet_scraper.sources.templates import RenascansTemplate


class RenaScansSourceProvider(RenascansTemplate):
    def __init__(self, **kwargs) -> None:
        super().__init__(
            group_name="Renascans",
            source_id="en.rena_scans",
            name="Rena Scans",
            version=1,
            languages=["en"],
            base_url="https://renascans.net",
            headers={"Sec-Fetch-Site": "same-origin"},
            **kwargs,
        )

    @override
    async def _on_initialize(self) -> None:
        self.cdn_image_url = f"{self.base_url}/uploads/"


SourceProvider.register_source(RenaScansSourceProvider)
