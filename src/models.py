"""Data models and schemas for Aster & Row Support Agent."""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class DocumentMetadata(BaseModel):
    document_id: str
    title: str
    status: str  # active, superseded, draft
    effective_date: Optional[str] = None
    last_reviewed: Optional[str] = None
    superseded_date: Optional[str] = None
    audience: Optional[str] = "customer"  # customer, internal
    policy_authority: Optional[str] = "official"  # official, none
    supersedes: Optional[str] = None
    superseded_by: Optional[str] = None
    customer_answering: bool = True
    filename: str

class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    heading: str
    heading_level: int
    content: str
    metadata: DocumentMetadata
    is_authoritative: bool = True
    score: float = 0.0

class OrderItem(BaseModel):
    sku: str
    name: str
    quantity: int
    final_sale: bool = False

class SanitizedOrder(BaseModel):
    order_id: str
    membership_tier: str
    items: List[OrderItem] = Field(default_factory=list)
    placed_at: str
    status: str
    status_updated_at: Optional[str] = None
    shipped_at: Optional[str] = None
    delivered_at: Optional[str] = None
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    estimated_delivery: Optional[str] = None
    customer_safe_message: Optional[str] = None

class SourceCitation(BaseModel):
    filename: str
    heading: str
    document_id: Optional[str] = None

class AgentResponse(BaseModel):
    answer: str
    sources: List[SourceCitation] = Field(default_factory=list)
    handoff: bool = False
    handoff_reason: Optional[str] = None
    tool_called: Optional[str] = None
    tool_arguments: Optional[Dict[str, Any]] = None
    trace: Optional[Dict[str, Any]] = None

class Message(BaseModel):
    role: str  # user, assistant, system
    content: str
    timestamp: Optional[str] = None

class SessionState(BaseModel):
    session_id: str
    messages: List[Message] = Field(default_factory=list)
    last_order_id: Optional[str] = None
    last_topic: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
