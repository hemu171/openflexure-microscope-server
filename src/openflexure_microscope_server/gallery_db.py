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


class OFMGalleryBase(orm.DeclarativeBase):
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

    gallery_added_data: orm.Mapped[dict] = orm.mapped_column(sa.JSON)
    """Extra data added by the gallery UI.

    This should not be changed server side, or affect the hash.
    """


def _new_gallery_db_engine(db_file: str) -> sa.Engine:
    """Create a new databse engine with the correct schema ther the Gallery.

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
        self.sync_db_with_file_sytstem()

    def sync_db_with_file_system(self) -> None:
        """Sync the database with the file system.

        This is run when the microscope first loads. It can also be manually called if
        the data is changed on disk. It shouldn't be needed in other situations.
        """
        # TODO

    @contextmanager
    def session(self) -> Iterator[sa.Session]:
        """Yeild a database session. Commit on completion, rollback on error."""
        with sa.Session(self._engine) as session:
            try:
                yield session
                session.commit()
            except:
                # Rollback on unhandled error
                session.rollback()
                raise

    @abstractmethod
    def _list_all_items_on_file_system(self) -> list[str]:
        """List all the items on this file system."""

    @abstractmethod
    def _hash(self, path: str) -> str:
        """Create a unique hash for an item.

        :param path: The normalised relative posixpath for the item to hash.

        :return: A unique identifier to check if the item has changed. For large items
            that are a folder of data it is not recommended to hash the entire file as
            this is slow. Instead hash just enough information about the item is
            unchanged.
        """

    def get(self, path: str) -> Optional[GalleryEntry]:
        """Get a single item from the gallery database.

        :param path: The normalised relative posixpath for the item to hash.

        :return: The GalleryEntry that matches the path, or None if nothing matches.
        """
        with self.session() as session:
            return session.get(GalleryEntry, path)

    @abstractmethod
    def add(self, item: GalleryEntry) -> None:
        """Add an item to the gallery database."""

    @abstractmethod
    def delete(self, path: str) -> None:
        """Delete an item from the gallery database."""
