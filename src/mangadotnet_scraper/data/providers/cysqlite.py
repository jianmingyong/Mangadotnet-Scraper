from collections.abc import Iterator
from typing import Final, Literal, override

from peewee import (
    AutoField,
    BooleanField,
    IntegerField,
    IntegrityError,
    JSONField,
    Model,
    TextField,
)
from playhouse.cysqlite_ext import CySqliteDatabase
from playhouse.migrate import SchemaMigrator, SqliteMigrator, migrate

from mangadotnet_scraper.data import Data, SourceEntry, SourceEntryChapter


def _default_list() -> list:
    return []


class TableVersionEntity(Model):
    class Meta:
        table_name = "db_version"

    table_name = TextField(primary_key=True)
    version = IntegerField(default=1)


class SourceEntity(Model):
    class Meta:
        table_name = "source"

    source_id = TextField(primary_key=True)
    version = IntegerField(default=1)


class SourceEntryEntity(Model):
    class Meta:
        table_name = "source_entry"
        indexes = (
            (("source_id", "manga_id"), True),
            (("source_id", "link"), True),
        )

    rowid = AutoField(primary_key=True)
    source_id = TextField()
    manga_id = TextField()
    title = TextField()
    alt_titles = TextField(null=True)
    link = TextField()
    mangabaka_id = IntegerField(null=True)
    mangadot_id = IntegerField(null=True)
    manual_mapping_override = BooleanField(default=False)
    skip_upload = BooleanField(default=False)
    chapters = JSONField(default=_default_list)


class CySqliteData(Data):
    database: Final[CySqliteDatabase]

    _initialized: bool

    def __init__(self, database: str | None = "data.db") -> None:
        self.database = CySqliteDatabase(
            database or "data.db",
            pragmas={
                "journal_mode": "wal",
                "foreign_keys": 1,
            },
        )
        self._initialized = False

    @override
    def initialize(self) -> None:
        if self._initialized:
            return

        self.database.connect()
        self.database.bind([TableVersionEntity, SourceEntity, SourceEntryEntity])

        with self.database.atomic():
            self.database.create_tables(
                [TableVersionEntity, SourceEntity, SourceEntryEntity]
            )

            TableVersionEntity.insert_many(
                [
                    {
                        TableVersionEntity.table_name: "source",
                        TableVersionEntity.version: 1,
                    },
                    {
                        TableVersionEntity.table_name: "source_entry",
                        TableVersionEntity.version: 1,
                    },
                ]
            ).on_conflict_ignore().execute()

        migrator: SqliteMigrator = SchemaMigrator.from_database(self.database)

        module_manga = TableVersionEntity.get_or_none(
            TableVersionEntity.table_name == "module_manga"
        )

        if module_manga is not None:
            with self.database.atomic():
                migrate(
                    migrator.sql(
                        """
                        INSERT INTO source_entry (
                            rowid,
                            source_id,
                            manga_id,
                            link,
                            title,
                            alt_titles,
                            mangabaka_id,
                            mangadot_id,
                            manual_mapping_override,
                            skip_upload,
                            chapters
                        ) SELECT
                            rowid,
                            CONCAT('en.', module_id),
                            manga_id,
                            link,
                            title,
                            alt_titles,
                            mangabaka_id,
                            mangadotnet_id,
                            manual_override,
                            skip_upload,
                            '[]'
                        FROM module_manga;
                        """
                    ),
                    migrator.drop_table("module"),
                    migrator.drop_table("module_chapter"),
                    migrator.drop_table("module_manga"),
                )

                TableVersionEntity.delete().where(
                    # pyrefly: ignore[bad-argument-count]
                    TableVersionEntity.table_name.in_(
                        # pyrefly: ignore[bad-argument-type]
                        ["module", "module_manga", "module_chapter"]
                    )
                ).execute()

        self._initialized = True

    @override
    def close(self) -> None:
        if not self.database.is_closed:
            self.database.close()

    @override
    def has_source_entry(self, source_id: str, manga_id: str, link: str) -> bool:
        return bool(
            SourceEntryEntity.select()
            .where(
                # pyrefly: ignore[unsupported-operation]
                (SourceEntryEntity.source_id == source_id)
                & (
                    # pyrefly: ignore[unsupported-operation]
                    (SourceEntryEntity.manga_id == manga_id)
                    | (SourceEntryEntity.link == link)
                )
            )
            .count()
        )

    @override
    def add_source_entry(
        self, source_id: str, manga_id: str, title: str, link: str
    ) -> bool:
        try:
            with self.database.atomic():
                SourceEntryEntity.create(
                    source_id=source_id,
                    manga_id=manga_id,
                    title=title,
                    link=link,
                )
            return True
        except IntegrityError:
            return False

    @override
    def delete_source_entry(self, id: int) -> None:
        with self.database.atomic():
            SourceEntryEntity.delete_by_id(id)

    @override
    def get_source_entry(self, rowid: int) -> SourceEntry:
        entry = SourceEntryEntity.get_by_id(rowid)

        return SourceEntry(
            rowid=entry.rowid,
            source_id=entry.source_id,
            manga_id=entry.manga_id,
            title=entry.title,
            alt_titles=entry.alt_titles.splitlines() if entry.alt_titles else [],
            link=entry.link,
            mangabaka_id=entry.mangabaka_id,
            mangadot_id=entry.mangadot_id,
            manual_mapping_override=entry.manual_mapping_override,
            skip_upload=entry.skip_upload,
            chapters=[
                SourceEntryChapter.from_dict(chapter) for chapter in entry.chapters
            ],
        )

    @override
    def get_source_entries(
        self,
        source_id: str,
        order_by: Literal["rowid", "title"] = "rowid",
    ) -> Iterator[SourceEntry]:
        match order_by:
            case "rowid":
                _order_by = SourceEntryEntity.rowid

            case "title":
                _order_by = SourceEntryEntity.title

        for entry in (
            SourceEntryEntity.select()
            .where(SourceEntryEntity.source_id == source_id)
            .order_by(_order_by)
            .iterator()
        ):
            entry: SourceEntryEntity

            yield SourceEntry(
                rowid=entry.rowid,
                source_id=entry.source_id,
                manga_id=entry.manga_id,
                title=entry.title,
                alt_titles=entry.alt_titles.splitlines() if entry.alt_titles else [],
                link=entry.link,
                mangabaka_id=entry.mangabaka_id,
                mangadot_id=entry.mangadot_id,
                manual_mapping_override=entry.manual_mapping_override,
                skip_upload=entry.skip_upload,
                chapters=[
                    SourceEntryChapter.from_dict(chapter) for chapter in entry.chapters
                ],
            )

    @override
    def update_source_entry(self, entry: SourceEntry) -> None:
        with self.database.atomic():
            entity = SourceEntryEntity.get_by_id(entry.rowid)
            entity.source_id = entry.source_id
            entity.manga_id = entry.manga_id
            entity.title = entry.title
            entity.alt_titles = (
                "\n".join(entry.alt_titles) if len(entry.alt_titles) > 0 else None
            )
            entity.link = entry.link
            entity.mangabaka_id = entry.mangabaka_id
            entity.mangadot_id = entry.mangadot_id
            entity.manual_mapping_override = entry.manual_mapping_override
            entity.skip_upload = entry.skip_upload
            entity.chapters = [chapter.to_dict() for chapter in entry.chapters]

            if len(entity.dirty_fields) > 0:
                entity.save(only=entity.dirty_fields)
