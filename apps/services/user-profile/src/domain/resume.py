from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ExtractedEntity(BaseModel):
    text: str
    entity_type: str  # "skill"|"technology"|"tool"|"framework"|"degree"|"certification"
    start_pos: int
    end_pos: int
    confidence: float = Field(ge=0.0, le=1.0)

class ResumeMetadata(BaseModel):
    file_type: str  # "pdf"|"docx"|"txt"
    file_size: int
    page_count: Optional[int] = None
    parse_confidence: float = Field(ge=0.0, le=1.0)
    extraction_method: str = Field(..., description="unstructured|spacy|custom")
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

class ParsedSections(BaseModel):
    education: List[str] = Field(default_factory=list)  # extracted text blocks
    experience: List[str] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)

class StructuredResume(BaseModel):
    metadata: ResumeMetadata
    parsed_sections: ParsedSections
    extracted_entities: List[ExtractedEntity]
    normalized_format: Dict[str, Any]  # maps to candidate profile structure
    warnings: List[str] = Field(default_factory=list, description="Extraction warnings")
