import uuid
import random
import string
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .models import UploadInitRequest, UploadInitResponse, FinalizeRequest, FinalizeResponse
from .database import get_supabase

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def generate_short_code(length=4):
    chars = string.ascii_uppercase + string.digits
    # Avoid ambiguous characters if we wanted, but keeping simple for now
    return ''.join(random.choices(chars, k=length))

@app.get("/")
def health_check():
    return {"status": "ok", "service": "sendviacli-backend"}

@app.post("/api/upload", response_model=UploadInitResponse)
def init_upload(req: UploadInitRequest):
    """
    1. Generate a UUID for the file
    2. Create a signed Upload URL from Supabase Storage
    """
    file_uuid = str(uuid.uuid4())
    supabase = get_supabase()
    
    # Path: uploads/{uuid}/{filename}
    file_path = f"{file_uuid}/{req.filename}"
    
    try:
        # Debug: Check if bucket exists/is accessible (list files)
        # print("DEBUG: Checking bucket access...")
        # supabase.storage.from_("uploads").list()
        
        print(f"DEBUG: Creating signed upload URL for {file_path}")
        res = supabase.storage.from_("uploads").create_signed_upload_url(file_path)
        print(f"DEBUG: Supabase Response: {res}")
        
        # Check for various error formats
        if isinstance(res, dict):
            if "error" in res:
                raise HTTPException(status_code=500, detail=f"Supabase Error: {res['error']}")
            # Try multiple variations of the key
            upload_url = res.get("signedUrl") or res.get("signed_url") or res.get("signedURL")
        elif hasattr(res, 'error') and res.error:
             # Some versions return an object
             raise HTTPException(status_code=500, detail=f"Supabase Error: {res.error}")
        else:
             # Try accessing as dict if possible, or object attributes
             upload_url = getattr(res, "signedUrl", None) or \
                          getattr(res, "signed_url", None) or \
                          getattr(res, "signedURL", None)

        if not upload_url:
             raise HTTPException(status_code=500, detail=f"Failed to get URL. Raw response keys: {list(res.keys()) if isinstance(res, dict) else 'Not a dict'}")
             
        return UploadInitResponse(upload_url=upload_url, file_uuid=file_uuid)
    except Exception as e:
        print(f"Error generating upload URL: {e}")
        # Return the specific error to the client for debugging
        raise HTTPException(status_code=500, detail=f"Backend Exception: {str(e)}")

@app.post("/api/finalize", response_model=FinalizeResponse)
def finalize_upload(req: FinalizeRequest):
    """
    1. Called after CLI successfully PUTs the file.
    2. Generate Short Code.
    3. Insert metadata into Supabase DB.
    """
    supabase = get_supabase()
    
    # Retry loop for collision avoidance
    for _ in range(5):
        code = generate_short_code()
        # Check collision
        # Select * from files where code=code
        existing = supabase.table("files").select("id").eq("code", code).execute()
        if not existing.data:
            # Unique
            break
    else:
        raise HTTPException(status_code=500, detail="Failed to generate unique code, try again.")
    
    # Insert
    data = {
        "code": code,
        "filename": req.filename,
        "id": req.file_uuid, # We use the same UUID if we want, or a new one. Let's use the file_uuid as primary key or store it.
        # Schema has 'id' as primary key. Let's use the file_uuid there.
    }
    
    # Note: Our schema definition in deployment_guide said: id uuid default gen_random_uuid()
    # But we want to link it to the storage path which used file_uuid.
    # So we should probably force the ID to be the file_uuid so we can find the file later easily.
    # OR we store 'storage_path' column.
    # Let's adjust data: we will rely on implicit Convention: path = uploads/{id}/{filename}
    
    try:
        # We explicitly set ID to link with storage
        data["id"] = req.file_uuid 
        res = supabase.table("files").insert(data).execute()
        return FinalizeResponse(code=code)
    except Exception as e:
        print(f"Error saving metadata: {e}")
        raise HTTPException(status_code=500, detail="Failed to save metadata")

@app.get("/api/resolve/{code}")
def resolve_code(code: str):
    """
    1. Look up code in DB
    2. Get Download URL
    """
    supabase = get_supabase()
    
    # Lookup
    res = supabase.table("files").select("*").eq("code", code).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Code not found")
    
    record = res.data[0]
    file_uuid = record["id"]
    filename = record["filename"]
    
    file_path = f"{file_uuid}/{filename}"
    
    # Generate Download URL
    try:
        # download=True usually adds content-disposition header if supported
        url_res = supabase.storage.from_("uploads").create_signed_url(file_path, 3600, options={'download': True}) 
        # Standard supabase-py: create_signed_url(path, expiry)
        
        # Check return format
        download_url = url_res.get("signedURL")
        
        if not download_url:
             raise HTTPException(status_code=500, detail="Failed to generate download URL")
             
        return {"download_url": download_url, "filename": filename}
    except Exception as e:
         raise HTTPException(status_code=500, detail=str(e))
