import asyncio
import logging
import sys
from argparse import ArgumentParser, Namespace
from typing import cast

from playwright.async_api import Browser as PlaywrightBrowser
from rich import get_console

from mangadotnet_scraper.camoufox_utils import Browser, create_browser
from mangadotnet_scraper.config.providers import JsonConfig
from mangadotnet_scraper.data.providers import CySqliteData
from mangadotnet_scraper.utilities import debugger_is_active

if sys.platform == "linux":
    import uvloop

from mangadotnet_scraper.app import App

logger = logging.getLogger("mangadotnet_scraper")


def main() -> int | str | None:
    parser = ArgumentParser()

    parser.add_argument(
        "-i",
        "--interactive",
        nargs="?",
        type=bool,
        default=True,
        dest="interactive",
        help="Run interactive console program (default: True)",
    )

    parser.add_argument(
        "--config-file",
        nargs="?",
        type=str,
        default="config.json",
        help="Set config file (default: config.json)",
    )

    parser.add_argument(
        "--data-file",
        nargs="?",
        type=str,
        default="data.db",
        help="Set data file (default: data.db)",
    )

    parser.add_argument(
        "--token",
        nargs="?",
        type=str,
        help="MangaDot upload token",
    )

    parser.add_argument(
        "--fetch-concurrency",
        type=int,
        nargs="?",
        default=12,
        help="Source(s) fetch concurrency (default: 12)",
    )

    parser.add_argument(
        "--download-concurrency",
        type=int,
        nargs="?",
        default=12,
        help="Source(s) download concurrency (default: 12)",
    )

    parser.add_argument(
        "--upload-concurrency",
        type=int,
        nargs="?",
        default=10,
        help="MangaDot upload concurrency (default: 10)",
    )

    parser.add_argument(
        "--upload-chunk-size",
        type=int,
        nargs="?",
        default=4 * 1024 * 1024,
        help="MangaDot upload chunk size in bytes (default: 4MB)",
    )

    parser.add_argument(
        "--upload-verify-duration",
        type=int,
        nargs="?",
        default=60,
        help="MangaDot upload verification duration in seconds (default: 60)",
    )

    logging.basicConfig(
        level=logging.DEBUG if debugger_is_active() else logging.INFO,
        format="%(asctime)s [%(levelname)s] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        filename="mangadotnet_scraper.log",
        encoding="utf-8",
    )

    logging.getLogger("peewee").setLevel(logging.INFO)

    args = parser.parse_args()

    try:
        if args.interactive:
            if sys.platform == "linux":
                uvloop.run(initialize_interactive_app(args))
            else:
                asyncio.run(initialize_interactive_app(args))
    except Exception as error:
        logger.exception("Unhandled exception caught")
        print(error)
        return 1
    except KeyboardInterrupt:
        print("Program interrupted by user.")
    except SystemExit as error:
        return error.code

    return 0


async def initialize_interactive_app(args: Namespace) -> None:
    try:
        get_console().rule("MangaDot Scraper and Uploader")

        logger.info("Loading config from %s", args.config_file)
        get_console().print("Loading config from", args.config_file)

        config = JsonConfig(args.config_file)
        config.load()

        if args.token:
            config.mangadot_user_token = args.token

        if args.fetch_concurrency:
            config.fetch_concurrency = args.fetch_concurrency

        if args.download_concurrency:
            config.download_concurrency = args.download_concurrency

        if args.upload_concurrency:
            config.upload_concurrency = args.upload_concurrency

        if args.upload_chunk_size:
            config.upload_chunk_size = args.upload_chunk_size

        if args.upload_verify_duration:
            config.upload_verify_duration = args.upload_verify_duration

        logger.info("Loading data from %s", args.data_file)
        get_console().print("Loading data from", args.data_file)

        with CySqliteData(args.data_file) as data:
            logger.info("Preparing camoufox browser")
            get_console().print("Preparing camoufox browser")

            async with (
                create_browser() as playwright_browser,
                Browser(
                    cast(PlaywrightBrowser, playwright_browser)
                ) as browser,
                App(config, data, browser) as app,
            ):
                await app.run()
    finally:
        config.save()
