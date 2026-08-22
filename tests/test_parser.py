"""Unit tests for knowledge base markdown and frontmatter parser."""

import pytest
from pathlib import Path
from src.knowledge_base.parser import parse_all_documents, parse_document
from src.config import KNOWLEDGE_BASE_DIR

def test_parse_all_documents():
    chunks = parse_all_documents(KNOWLEDGE_BASE_DIR)
    assert len(chunks) > 30
    
    # Check current returns policy is authoritative
    current_chunks = [c for c in chunks if c.filename == "01-returns-policy-current.md"]
    assert len(current_chunks) > 0
    for c in current_chunks:
        assert c.is_authoritative is True

    # Check legacy returns policy is NOT authoritative
    legacy_chunks = [c for c in chunks if c.filename == "02-returns-policy-legacy.md"]
    assert len(legacy_chunks) > 0
    for c in legacy_chunks:
        assert c.is_authoritative is False

    # Check migration scratchpad is NOT authoritative
    migration_chunks = [c for c in chunks if c.filename == "14-internal-content-migration-notes.md"]
    assert len(migration_chunks) > 0
    for c in migration_chunks:
        assert c.is_authoritative is False
