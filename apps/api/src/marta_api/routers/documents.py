"""Document routes."""

import uuid
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from marta_api.auth.deps import CurrentUser, MemberUser
from marta_api.dependencies import DocumentPipelineDep, DocumentRepositoryDep
from marta_api.services import documents as documents_service
from marta_contracts.documents import DocumentResponse
from marta_core.enums import DocumentStatus

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_document(
    user: MemberUser,
    document_repo: DocumentRepositoryDep,
    pipeline: DocumentPipelineDep,
    file: Annotated[UploadFile, File(...)],
) -> DocumentResponse:
    content = await file.read()
    try:
        document = await documents_service.upload_document(
            document_repo=document_repo,
            pipeline=pipeline,
            user=user,
            filename=file.filename or "document.pdf",
            content=content,
            content_type=file.content_type,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {exc}",
        ) from exc

    return DocumentResponse(
        id=document.id,
        title=document.title,
        status=DocumentStatus(document.status),
        mime_type=document.mime_type,
        created_at=document.created_at,
        error_message=document.error_message,
    )


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    user: CurrentUser,
    document_repo: DocumentRepositoryDep,
) -> list[DocumentResponse]:
    documents = await document_repo.get_documents(deleted_at=None)
    return [
        DocumentResponse(
            id=document.id,
            title=document.title,
            status=DocumentStatus(document.status),
            mime_type=document.mime_type,
            created_at=document.created_at,
            error_message=document.error_message,
        )
        for document in documents
    ]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: uuid.UUID,
    user: CurrentUser,
    document_repo: DocumentRepositoryDep,
) -> DocumentResponse:
    document = await document_repo.get_document(
        id=document_id,
        deleted_at=None,
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )
    return DocumentResponse(
        id=document.id,
        title=document.title,
        status=DocumentStatus(document.status),
        mime_type=document.mime_type,
        created_at=document.created_at,
        error_message=document.error_message,
    )


@router.post("/{document_id}/reindex", response_model=DocumentResponse)
async def reindex_document(
    document_id: uuid.UUID,
    user: MemberUser,
    document_repo: DocumentRepositoryDep,
    pipeline: DocumentPipelineDep,
) -> DocumentResponse:
    document = await document_repo.get_document(id=document_id, deleted_at=None)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    try:
        task_id = await documents_service.reindex_document(
            document=document,
            pipeline=pipeline,
            reset_processing_artifacts=document_repo.reset_processing_artifacts,
            update_document=document_repo.update_document,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    return DocumentResponse(
        id=document.id,
        title=document.title,
        status=DocumentStatus(document.status),
        mime_type=document.mime_type,
        created_at=document.created_at,
        error_message=document.error_message,
        task_id=task_id,
    )
