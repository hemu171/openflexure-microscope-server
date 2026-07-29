"""Defines the database used by Things providing data to the gallery."""

import os
from abc import ABC, abstractmethod
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator, Optional

import sqlalchemy as sa
from sqlalchemy import orm

GALLERY_DB_SCHEMA_VERSION = 1
GALLERY_DB_NAME = "gallery.db"


class OFMGalleryBase(orm.MappedAsDataclass, orm.DeclarativeBase):
    """Create a base class for all ofm gallery databases.

    This is required by sqlalchemy, it will not allow tables to directly subclass
    DeclarativeBase. Each datacase subclassed from this will be created when
    for each `OFMGalleryDBEngine`.
    """


class GalleryEntry(OFMGalleryBase):
    """A class to defined gallery entries and their table.

    Do not update this without updating the schema version and creating way to migrate.
    """

    __tablename__ = "gallery_entries"

    path: orm.Mapped[str] = orm.mapped_column(primary_key=True)
    """The path on disk relative to the base data directory.

    This must always be the normalised posix path relative to the data directory.
    """

    hash: orm.Mapped[str] = orm.mapped_column()
    """A hash for checking if the file has updated.

    Each gallery providing Thing can choose its own hashing method.
    """

    created: orm.Mapped[datetime] = orm.mapped_column()
    """The created time.

    This is separated from gallery_info so it can be used for sorting and filtering."""

    modified: orm.Mapped[datetime] = orm.mapped_column()
    """The created time.

    This is separated from gallery_info so it can be used for sorting and filtering."""

    card_type: orm.Mapped[str] = orm.mapped_column()
    """Name of the card type for the UI so it can interpret the metadata."""

    gallery_info: orm.Mapped[dict] = orm.mapped_column(sa.JSON)
    """The information that is shared with the gallery for the card."""

    thumbnail_source: orm.Mapped[str | None] = orm.mapped_column(default=None)
    """Either the path on disk (relative to the base data dir) or "://blob". """

    thumbnail_b64: orm.Mapped[str | None] = orm.mapped_column(default=None)
    """The base64 thumbnail if ``thumbnail_source`` is "://blob". """

    gallery_added_data: orm.Mapped[dict] = orm.mapped_column(
        sa.JSON, default_factory=dict
    )
    """Extra data added by the gallery UI.

    This should not be changed server side, or affect the hash.
    """


def _new_gallery_db_engine(db_file: str) -> sa.Engine:
    """Create a new database engine with the correct schema for the Gallery.

    Note that no migration yet exists as this is on the first schema.
    """
    engine = sa.create_engine(f"sqlite:///{db_file}")
    with engine.begin() as conn:
        # Read SQLite "user_version" as this is our schema versioning.
        version = conn.exec_driver_sql("PRAGMA user_version").scalar_one()

        # Version is zero if never used. Create the database tables
        if version == 0:
            OFMGalleryBase.metadata.create_all(conn)
            conn.exec_driver_sql(f"PRAGMA user_version = {GALLERY_DB_SCHEMA_VERSION}")
            return engine

        if version == GALLERY_DB_SCHEMA_VERSION:
            return engine

        # Unknown gallery schema version.
        raise RuntimeError(
            f"Gallery schema {version} for database {engine.url} is invalid."
        )


class OFMGalleryDBEngine(ABC):
    """A database engine that can be subclassed for different Gallery providers."""

    def __init__(self, data_dir: str) -> None:
        """Initialise the database engine."""
        self._data_dir = data_dir
        db_file = os.path.join(data_dir, GALLERY_DB_NAME)
        self._engine = _new_gallery_db_engine(db_file)
        self.sync_db_with_file_system()

    @contextmanager
    def session(self, write: bool) -> Iterator[orm.Session]:
        """Yield a database session. Commit on completion, rollback on error."""
        with orm.Session(self._engine) as session:
            try:
                yield session
                if write:
                    session.commit()
            except:
                if write:
                    session.rollback()
                raise

    def sync_db_with_file_system(self) -> None:
        """Sync the database with the file system.

        This is run when the microscope first loads. It can also be manually called if
        the data is changed on disk. It shouldn't be needed in other situations.
        """
        fs_items = self._list_all_items_on_file_system()
        unchecked_db_items = {entry.path: entry for entry in self.get_all()}

        with self.session(write=True) as session:
            for fs_item in fs_items:
                if fs_item not in unchecked_db_items:
                    session.add(self._generate_entry(fs_item))
                    continue

                # Pop form unchecked as we are now checking the item
                db_item = unchecked_db_items.pop(fs_item)
                expected_hash = self._hash(fs_item)

                if db_item.hash != expected_hash:
                    session.merge(
                        self._generate_entry(
                            fs_item, gallery_added_data=db_item.gallery_added_data
                        )
                    )

            # Remove any items from database that are no longer on disk
            for item in unchecked_db_items.values():
                session.delete(item)

    @abstractmethod
    def _list_all_items_on_file_system(self) -> list[str]:
        """List all the items on this file system.

        :return: A list of paths.
        """

    @abstractmethod
    def _hash(self, path: str) -> str:
        """Create a unique hash for an item.

        :param path: The normalised relative posixpath for the item to hash.

        :return: A unique identifier to check if the item has changed. For large items
            that are a folder of data it is not recommended to hash the entire file as
            this is slow. Instead hash just enough information about the item is
            unchanged.
        """

    @abstractmethod
    def _generate_entry(
        self, path: str, gallery_added_data: Optional[dict] = None
    ) -> GalleryEntry:
        """Create a GalleryEntry for an item based on the data on disk.

        :param path: The normalised relative posixpath for the item to hash.
        :param gallery_added_data: Any data added ny the gallery, this can be used to
            persist gallery added data even if item is modified on disk.

        :return: A GalleryEntry for the item.
        """

    def get(self, path: str) -> Optional[GalleryEntry]:
        """Get a single item from the gallery database.

        :param path: The normalised relative posixpath for the item to hash.

        :return: The GalleryEntry that matches the path, or None if nothing matches.
        """
        with self.session(write=False) as session:
            return session.get(GalleryEntry, path)

    def get_all(self) -> list[GalleryEntry]:
        """Get a list of all Gallery Entries."""
        with self.session(write=False) as session:
            return list(session.scalars(sa.select(GalleryEntry)))

    @abstractmethod
    def add(self, item: GalleryEntry) -> None:
        """Add an item to the gallery database.

        This should be called when an item is added to disk.
        """

    @abstractmethod
    def delete(self, path: str) -> None:
        """Delete an item from the gallery database and the disk."""
