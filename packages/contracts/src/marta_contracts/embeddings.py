from pydantic import BaseModel, Field

from marta_core.enums import EmbedMode


class EmbedRequest(BaseModel):
    texts: list[str] = Field(min_length=1)
    mode: EmbedMode = EmbedMode.PASSAGE


class EmbedResponse(BaseModel):
    embeddings: list[list[float]]
    model_name: str
