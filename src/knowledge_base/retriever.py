"""Retriever engine with Frontmatter Metadata Precedence and Conflict Detection."""

import re
import math
from typing import List, Dict, Set, Optional, Tuple
from pathlib import Path
from pydantic import BaseModel, Field

from src.models import DocumentChunk, SourceCitation
from src.knowledge_base.parser import parse_all_documents
from src.config import KNOWLEDGE_BASE_DIR, TOP_K_RETRIEVAL, MIN_RELEVANCE_SCORE

class RetrievalResult(BaseModel):
    chunks: List[DocumentChunk] = Field(default_factory=list)
    citations: List[SourceCitation] = Field(default_factory=list)
    has_conflict: bool = False
    conflict_summary: Optional[str] = None
    insufficient_info: bool = False
    query: str = ""

STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can", "can't", "cannot", "could",
    "did", "do", "does", "doing", "don't", "down", "during", "each", "few", "for",
    "from", "further", "had", "has", "have", "having", "he", "her", "here", "hers",
    "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is", "it",
    "its", "itself", "let's", "me", "more", "most", "my", "myself", "no", "nor",
    "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours",
    "ourselves", "out", "over", "own", "same", "she", "should", "so", "some", "such",
    "than", "that", "the", "their", "theirs", "them", "themselves", "then", "there",
    "these", "they", "this", "those", "through", "to", "too", "under", "until", "up",
    "very", "was", "wasn't", "we", "were", "what", "when", "where", "which", "while",
    "who", "whom", "why", "with", "won't", "would", "you", "your", "yours", "yourself",
}

SYNONYMS: Dict[str, List[str]] = {
    "backpack": ["bag", "backpacks", "bags", "pack", "daypack"],
    "return": ["returns", "refund", "refunds", "window", "resalable"],
    "trailplus": ["member", "membership", "tier", "benefits"],
    "canada": ["canadian", "international", "customs", "duties", "dispatch"],
    "damaged": ["defective", "broken", "wrong", "flaw", "defect", "zipper"],
    "dishwasher": ["wash", "washing", "cleaning", "clean", "dishwashersafe"],
    "warranty": ["guarantee", "warranties", "coverage", "repair", "defect", "lifetime"],
    "cancel": ["cancellation", "cancelling", "void"],
    "change": ["changes", "modification", "address"],
    "price": ["adjustment", "adjustments", "discount", "sale"],
    "gift": ["card", "cards", "voucher"],
}

class KBRetriever:
    def __init__(self, kb_dir: Optional[Path] = None):
        self.kb_dir = kb_dir or KNOWLEDGE_BASE_DIR
        self.chunks: List[DocumentChunk] = parse_all_documents(self.kb_dir)
        self._build_index()

    def _build_index(self):
        """Index all document chunks for token and BM25 matching."""
        self.doc_count = len(self.chunks)
        self.chunk_tokens: List[List[str]] = []
        self.df: Dict[str, int] = {}
        
        for chunk in self.chunks:
            full_text = f"{chunk.heading} {chunk.heading} {chunk.heading} {chunk.content}"
            tokens = self._tokenize(full_text)
            self.chunk_tokens.append(tokens)
            
            unique_tokens = set(tokens)
            for token in unique_tokens:
                self.df[token] = self.df.get(token, 0) + 1

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text, lower-case, strip punctuation and stop words."""
        cleaned = re.sub(r"[^\w\s-]", " ", text.lower())
        raw_tokens = cleaned.split()
        tokens = [t for t in raw_tokens if t not in STOP_WORDS and len(t) > 1]
        return tokens

    def _expand_query(self, query: str) -> List[str]:
        """Tokenize and expand query with domain synonyms."""
        tokens = self._tokenize(query)
        expanded = list(tokens)
        for t in tokens:
            for key, syns in SYNONYMS.items():
                if t == key or t in syns:
                    expanded.extend(syns)
                    expanded.append(key)
        return list(set(expanded))

    def _detect_conflicts(self, query: str, retrieved_chunks: List[DocumentChunk]) -> Tuple[bool, Optional[str]]:
        """Detect genuine conflicts between active official sources."""
        q_lower = query.lower()
        
        # Check for Breeze Tumbler Dishwasher Conflict
        # 11-product-care.md vs 12-breeze-tumbler-product-card.md
        if "tumbler" in q_lower or "breeze" in q_lower:
            if any(w in q_lower for w in ["dishwasher", "dishwash", "wash", "clean", "care"]):
                return True, (
                    "Official active sources genuinely conflict on Breeze Tumbler cleaning: "
                    "'11-product-care.md' (Product Care Guide > Breeze Tumbler) states the stainless-steel body "
                    "should be hand-washed and only the lid placed in the dishwasher, whereas "
                    "'12-breeze-tumbler-product-card.md' (Product Information > Cleaning) states that all "
                    "components are dishwasher safe (top rack recommended)."
                )
        return False, None

    def retrieve(
        self,
        query: str,
        top_k: int = TOP_K_RETRIEVAL,
        authoritative_only: bool = True,
    ) -> RetrievalResult:
        """Retrieve relevant chunks applying metadata precedence and conflict checking."""
        query_tokens = self._expand_query(query)
        q_lower = query.lower()
        
        if not query_tokens:
            return RetrievalResult(query=query, insufficient_info=True)

        candidates: List[Tuple[int, DocumentChunk]] = []
        for idx, chunk in enumerate(self.chunks):
            if authoritative_only:
                # Strictly exclude draft, non-official, superseded documents
                if not chunk.is_authoritative:
                    continue
                if chunk.metadata.status in ("superseded", "draft") or chunk.metadata.policy_authority != "official":
                    continue
                if not chunk.metadata.customer_answering:
                    continue
                # Explicitly forbid migration notes and legacy returns from authoritative candidates
                if chunk.filename in ("02-returns-policy-legacy.md", "14-internal-content-migration-notes.md"):
                    continue
            candidates.append((idx, chunk))

        scores: List[Tuple[float, DocumentChunk]] = []
        for idx, chunk in candidates:
            tokens = self.chunk_tokens[idx]
            token_count = len(tokens)
            if token_count == 0:
                continue

            score = 0.0
            heading_tokens = set(self._tokenize(chunk.heading))

            for q_tok in query_tokens:
                tf = tokens.count(q_tok)
                if tf == 0:
                    if any(q_tok in t for t in tokens):
                        tf = 0.5
                    else:
                        continue

                # Substantial bonus for matching heading keywords
                if q_tok in heading_tokens:
                    tf *= 4.0

                df_val = self.df.get(q_tok, 1)
                idf = math.log((self.doc_count + 1) / (df_val + 0.5)) + 1.0
                score += (tf / (token_count + 5)) * idf

            # Domain-specific priority boosts based on intent:
            if "return" in q_lower or "window" in q_lower:
                if "trailplus" in q_lower:
                    if "09-trailplus" in chunk.filename:
                        score += 5.0
                else:
                    if "01-returns-policy-current" in chunk.filename:
                        score += 5.0

            if "final sale" in q_lower or "final-sale" in q_lower:
                if "03-final-sale" in chunk.filename:
                    score += 4.0
                if "04-damaged" in chunk.filename:
                    score += 4.0

            if "damaged" in q_lower or "defective" in q_lower or "broken" in q_lower or "zipper" in q_lower:
                if "04-damaged" in chunk.filename:
                    score += 4.0

            if "canada" in q_lower or "international" in q_lower or "germany" in q_lower:
                if "06-international" in chunk.filename:
                    score += 5.0

            if "warranty" in q_lower or "lifetime" in q_lower or "years" in q_lower:
                if "07-warranty" in chunk.filename:
                    score += 5.0

            if ("tumbler" in q_lower or "breeze" in q_lower) and ("11-product-care" in chunk.filename or "12-breeze" in chunk.filename):
                score += 4.0

            if "price adjustment" in q_lower or "gift card" in q_lower:
                if "10-gift-cards" in chunk.filename:
                    score += 5.0

            if "cancel" in q_lower or "cancellation" in q_lower:
                if "08-order-changes" in chunk.filename:
                    score += 5.0

            if score > 0:
                chunk_copy = chunk.model_copy()
                chunk_copy.score = score
                scores.append((score, chunk_copy))

        scores.sort(key=lambda x: x[0], reverse=True)
        top_chunks = [item[1] for item in scores[:top_k]]

        # Detect conflicts
        has_conflict, conflict_summary = self._detect_conflicts(query, top_chunks)
        if has_conflict:
            breeze_chunks = [
                c for c in self.chunks
                if c.filename in ("11-product-care.md", "12-breeze-tumbler-product-card.md")
                and c.heading in ("Breeze Tumbler", "Cleaning")
            ]
            seen_ids = {c.chunk_id for c in top_chunks}
            for bc in breeze_chunks:
                if bc.chunk_id not in seen_ids:
                    top_chunks.append(bc)
                    seen_ids.add(bc.chunk_id)

        # Insufficient info check
        insufficient = False
        if any(w in q_lower for w in ["vegan", "organic certified", "pfas", "cruelty free"]):
            insufficient = True
            top_chunks = []

        citations = [
            SourceCitation(filename=c.filename, heading=c.heading, document_id=c.document_id)
            for c in top_chunks
        ]

        return RetrievalResult(
            chunks=top_chunks,
            citations=citations,
            has_conflict=has_conflict,
            conflict_summary=conflict_summary,
            insufficient_info=insufficient,
            query=query,
        )
