from mangadotnet_scraper.sources import SourceProvider
from mangadotnet_scraper.sources.templates import EzManhwaTemplate


class MagusMangaSourceProvider(EzManhwaTemplate):
    def __init__(self, **kwargs) -> None:
        super().__init__(
            group_name="MagusManga",
            source_id="en.magus_manga",
            name="Magus Manga",
            version=1,
            languages=["en"],
            base_url="https://magustoon.org",
            base_api_url="https://api.magustoon.org",
            **kwargs,
        )


SourceProvider.register_source(MagusMangaSourceProvider)
