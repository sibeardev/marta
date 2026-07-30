"""Search routes — retrieval over indexed document chunks."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status

from marta_api.auth.deps import CurrentUser
from marta_api.services.retrieval import retrieve_context
from marta_contracts.search import SearchRequest, SearchResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search(
    body: SearchRequest,
    _user: CurrentUser,
) -> SearchResponse:
    """Embed the query and return similar chunks with scores."""
    try:
        chunks = await retrieve_context(body.query, top_k=body.top_k)
    except Exception as exc:
        logger.exception("Retrieval failed for search request")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Retrieval unavailable: {exc}",
        ) from exc

    return SearchResponse(query=body.query, chunks=chunks)
