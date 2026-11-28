import asyncio
import logging
import sys
from argparse import ArgumentParser, Namespace

from mangadotnet_scraper.utilities import debugger_is_active

if sys.platform == "linux":
    import uvloop

from mangadotnet_scraper.app import App


def main() -> int:
    parser = ArgumentParser()

    parser.add_argument(
        "-i",
        "--interactive",
        nargs="?",
        type=bool,
        default=True,
        help="Run interactive console program (default: True)",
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

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if debugger_is_active() else logging.INFO,
        format="%(asctime)s [%(levelname)s] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        filename="mangadotnet_scraper.log",
        encoding="utf-8",
    )

    logging.getLogger("peewee").setLevel(logging.INFO)

    try:
        if sys.platform == "linux":
            uvloop.run(initialize_app())
        else:
            asyncio.run(initialize_interactive_app(args))
    except Exception as error:
        logging.getLogger(__name__).exception("Unhandled exception caught")
        print(error)
        return 1

    return 0


async def initialize_app() -> None:
    async with App() as app:
        await app.run()


async def initialize_interactive_app(args: Namespace) -> None:
    async with App() as app:
        await app.run()
