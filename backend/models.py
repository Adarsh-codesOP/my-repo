from pydantic import BaseModel
from typing import Optional

class UploadInitRequest(BaseModel):
    filename: str
    size_bytes: int

class UploadInitResponse(BaseModel):
    upload_url: str
    file_uuid: str

class FinalizeRequest(BaseModel):
    file_uuid: str
    filename: str

class FinalizeResponse(BaseModel):
    code: str
    expires_at: Optional[str] = None
