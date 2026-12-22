from mangadotnet_scraper.sources import SourceProvider
from mangadotnet_scraper.sources.templates.iken import IkenTemplate


class VortexScansSourceProvider(IkenTemplate):
    def __init__(self, **kwargs) -> None:
        super().__init__(
            group_name="Vortex Scans",
            use_html_for_chapter=True,
            source_id="en.vortex_scans",
            name="Vortex Scans",
            version=1,
            languages=["en"],
            base_url="https://vortexscans.org",
            base_api_url="https://api.vortexscans.org",
            **kwargs,
        )


SourceProvider.register_source(VortexScansSourceProvider)
