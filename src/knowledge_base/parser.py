"""Markdown and YAML Frontmatter Parser for Knowledge Base Documents."""

import re
from pathlib import Path
from typing import List, Tuple, Dict, Any
import yaml

from src.models import DocumentMetadata, DocumentChunk

def parse_frontmatter(file_content: str) -> Tuple[Dict[str, Any], str]:
    """Extract YAML front matter and Markdown body from file content."""
    pattern = r"^---\s*\n(.*?)\n---\s*\n(.*)$"
    match = re.match(pattern, file_content, re.DOTALL)
    if match:
        yaml_text, body = match.groups()
        try:
            metadata = yaml.safe_load(yaml_text) or {}
        except Exception:
            metadata = {}
        return metadata, body.strip()
    return {}, file_content.strip()

def slugify(text: str) -> str:
    """Convert heading text to a clean URL/ID slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[-\s]+", "-", text)

def chunk_markdown_by_headings(body: str, metadata: DocumentMetadata) -> List[DocumentChunk]:
    """Split markdown body into section chunks by headings (#, ##, ###)."""
    lines = body.splitlines()
    chunks: List[DocumentChunk] = []
    
    current_heading = metadata.title or "General"
    current_level = 1
    current_lines: List[str] = []
    
    heading_pattern = re.compile(r"^(#{1,4})\s+(.+)$")
    
    is_authoritative = (
        metadata.status == "active"
        and metadata.policy_authority == "official"
        and metadata.customer_answering is not False
        and metadata.status != "superseded"
        and metadata.status != "draft"
    )

    for line in lines:
        match = heading_pattern.match(line)
        if match:
            # Save previous section if it has content
            content = "\n".join(current_lines).strip()
            if content:
                chunk_id = f"{metadata.document_id}#{slugify(current_heading)}"
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        document_id=metadata.document_id,
                        filename=metadata.filename,
                        heading=current_heading,
                        heading_level=current_level,
                        content=content,
                        metadata=metadata,
                        is_authoritative=is_authoritative,
                    )
                )
            
            # Start new section
            hashes, heading_text = match.groups()
            current_level = len(hashes)
            current_heading = heading_text.strip()
            current_lines = [line]
        else:
            current_lines.append(line)
            
    # Flush trailing section
    content = "\n".join(current_lines).strip()
    if content:
        chunk_id = f"{metadata.document_id}#{slugify(current_heading)}"
        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                document_id=metadata.document_id,
                filename=metadata.filename,
                heading=current_heading,
                heading_level=current_level,
                content=content,
                metadata=metadata,
                is_authoritative=is_authoritative,
            )
        )
        
    return chunks

def parse_document(file_path: Path) -> List[DocumentChunk]:
    """Parse a single markdown file into DocumentChunk objects."""
    with open(file_path, "r", encoding="utf-8") as f:
        raw_text = f.read()
        
    raw_meta, body = parse_frontmatter(raw_text)
    
    metadata = DocumentMetadata(
        document_id=str(raw_meta.get("document_id", file_path.stem)),
        title=str(raw_meta.get("title", file_path.stem)),
        status=str(raw_meta.get("status", "active")),
        effective_date=str(raw_meta.get("effective_date")) if raw_meta.get("effective_date") is not None else None,
        last_reviewed=str(raw_meta.get("last_reviewed")) if raw_meta.get("last_reviewed") is not None else None,
        superseded_date=str(raw_meta.get("superseded_date")) if raw_meta.get("superseded_date") is not None else None,
        audience=str(raw_meta.get("audience", "customer")),
        policy_authority=str(raw_meta.get("policy_authority", "official")),
        supersedes=str(raw_meta.get("supersedes")) if raw_meta.get("supersedes") is not None else None,
        superseded_by=str(raw_meta.get("superseded_by")) if raw_meta.get("superseded_by") is not None else None,
        customer_answering=bool(raw_meta.get("customer_answering", True)),
        filename=file_path.name,
    )
    
    return chunk_markdown_by_headings(body, metadata)

def parse_all_documents(kb_dir: Path) -> List[DocumentChunk]:
    """Parse all markdown files in the knowledge base directory."""
    all_chunks: List[DocumentChunk] = []
    files = sorted(list(kb_dir.glob("*.md")))
    for file_path in files:
        chunks = parse_document(file_path)
        all_chunks.extend(chunks)
    return all_chunks
