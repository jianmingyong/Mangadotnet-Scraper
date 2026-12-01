from mangadotnet_scraper.sources import SourceProvider
from mangadotnet_scraper.sources.templates import RenascansTemplate


class KenScansSourceProvider(RenascansTemplate):
    def __init__(self, **kwargs) -> None:
        super().__init__(
            group_name="Kenscans",
            source_id="en.ken_scans",
            name="Ken Scans",
            version=1,
            languages=["en"],
            base_url="https://kencomics.com",
            headers={"Sec-Fetch-Site": "same-origin"},
            **kwargs,
        )


SourceProvider.register_source(KenScansSourceProvider)
