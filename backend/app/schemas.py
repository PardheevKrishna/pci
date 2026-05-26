"""Request schemas for the PCI DataFlow API."""
from pydantic import BaseModel, Field


class SimulateRequest(BaseModel):
    """A tokenization what-if: the systems to convert from PAN to CRN."""
    tokenized: list[str] = Field(default_factory=list)
