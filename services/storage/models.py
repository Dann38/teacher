import uuid

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from database import db


class User(db.Model):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    created_at = Column(DateTime, nullable=False, default=func.now())


class Template(db.Model):
    __tablename__ = "templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    material_type = Column(String(20), unique=True, nullable=False)
    css = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    materials = relationship("Material", back_populates="template", foreign_keys="Material.template_id")


class Topic(db.Model):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    parent_id = Column(Integer, ForeignKey("topics.id", ondelete="RESTRICT"), nullable=True, index=True)

    __table_args__ = (
        UniqueConstraint("name", "parent_id", name="uq_topics_name_parent"),
    )

    parent = relationship("Topic", remote_side=[id], backref="children")
    materials = relationship("Material", back_populates="topic", foreign_keys="Material.topic_id")


class Material(db.Model):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    type = Column(String(20), nullable=False, index=True)
    template_id = Column(Integer, ForeignKey("templates.id", ondelete="SET NULL"), nullable=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True)
    status = Column(String(20), nullable=False, default="draft", index=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now(), index=True)

    template = relationship("Template", back_populates="materials", foreign_keys=[template_id])
    topic = relationship("Topic", back_populates="materials", foreign_keys=[topic_id])
    blocks = relationship("Block", back_populates="material", cascade="all, delete-orphan")
    drafts = relationship("Draft", back_populates="material", cascade="all, delete-orphan")


class Block(db.Model):
    __tablename__ = "blocks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    material_id = Column(Integer, ForeignKey("materials.id", ondelete="CASCADE"), nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)
    type = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    meta = Column("meta", JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("material_id", "sort_order", name="uq_blocks_material_sort"),
    )

    material = relationship("Material", back_populates="blocks")
    drafts = relationship("Draft", back_populates="block")


class Draft(db.Model):
    __tablename__ = "drafts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    material_id = Column(Integer, ForeignKey("materials.id", ondelete="CASCADE"), nullable=False, index=True)
    block_id = Column(Integer, ForeignKey("blocks.id", ondelete="CASCADE"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    material = relationship("Material", back_populates="drafts")
    block = relationship("Block", back_populates="drafts")


class StoredFile(db.Model):
    __tablename__ = "stored_files"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(500), nullable=False)
    storage_path = Column(String(1000), nullable=False)
    mime_type = Column(String(255), nullable=False)
    size = Column(Integer, nullable=False)
    category = Column(String(50), nullable=True, index=True)
    group_key = Column(String(255), nullable=True, index=True)
    version = Column(Integer, nullable=False, default=1)
    context = Column(JSON, nullable=True, index=True)
    checksum = Column(String(64), nullable=True)
    download_count = Column(Integer, nullable=False, default=0)
    deleted_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, nullable=False, default=func.now(), index=True)
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    versions = relationship("FileVersion", back_populates="file", cascade="all, delete-orphan")


class FileVersion(db.Model):
    __tablename__ = "file_versions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    file_id = Column(String(36), ForeignKey("stored_files.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    name = Column(String(500), nullable=False)
    storage_path = Column(String(1000), nullable=False)
    size = Column(Integer, nullable=False)
    checksum = Column(String(64), nullable=True)
    created_at = Column(DateTime, nullable=False, default=func.now())

    __table_args__ = (
        UniqueConstraint("file_id", "version", name="uq_file_versions_file_version"),
    )

    file = relationship("StoredFile", back_populates="versions")
