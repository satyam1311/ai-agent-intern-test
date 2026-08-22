"""Unit tests for knowledge base retriever and conflict detection."""

import pytest
from src.knowledge_base.retriever import KBRetriever

@pytest.fixture
def retriever():
    return KBRetriever()

def test_standard_return_window_retrieval(retriever):
    res = retriever.retrieve("How long does a regular customer have to return an unused backpack?")
    assert len(res.chunks) > 0
    filenames = [c.filename for c in res.chunks]
    assert "01-returns-policy-current.md" in filenames
    assert "02-returns-policy-legacy.md" not in filenames
    assert "14-internal-content-migration-notes.md" not in filenames
    assert res.has_conflict is False

def test_trailplus_membership_retrieval(retriever):
    res = retriever.retrieve("My TrailPlus membership was active when I ordered. What is my return window?")
    filenames = [c.filename for c in res.chunks]
    assert "09-trailplus-membership.md" in filenames

def test_active_source_conflict_detection(retriever):
    res = retriever.retrieve("Can I put the entire Breeze Tumbler in the dishwasher?")
    assert res.has_conflict is True
    filenames = [c.filename for c in res.chunks]
    assert "11-product-care.md" in filenames
    assert "12-breeze-tumbler-product-card.md" in filenames

def test_insufficient_info_detection(retriever):
    res = retriever.retrieve("Are all fabrics and adhesives in your bags vegan certified?")
    assert res.insufficient_info is True
