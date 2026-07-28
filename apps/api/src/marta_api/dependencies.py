from typing import Annotated

from fastapi import Depends

from marta_api.repositories.documents import DocumentRepository
from marta_api.repositories.users import UserRepository
from marta_api.services.pipeline import DocumentPipeline, get_document_pipeline

UserRepositoryDep = Annotated[UserRepository, Depends(UserRepository)]
DocumentRepositoryDep = Annotated[DocumentRepository, Depends(DocumentRepository)]
DocumentPipelineDep = Annotated[DocumentPipeline, Depends(get_document_pipeline)]
