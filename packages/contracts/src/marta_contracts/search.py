from pydantic import BaseModel, Field

from marta_contracts.chat import ContextChunk


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=50)


class SearchResponse(BaseModel):
    query: str
    chunks: list[ContextChunk]
