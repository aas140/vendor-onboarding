from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)
from pathlib import Path
from datetime import datetime, timezone, date
import json
import re
import uuid

from .models import VendorSubmission
from .engine import evaluate
from .llm import vendor_message, fallback_message
from .config import REQUIRED_DOCS


app = FastAPI(title="Vendor Onboarding API")

# -----------------------------
# DIRECTORIES
# -----------------------------

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


# -----------------------------
# DOCUMENT UPLOAD ENDPOINT
# -----------------------------

@app.post("/upload/{submission_id}")
async def upload_document(
    submission_id: str,
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    name_on_document: str = Form(""),
    expiry_date: str = Form("")
):

    # Validate submission ID to prevent unsafe folder paths
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", submission_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid submission ID"
        )

    # Validate document type
    if doc_type not in REQUIRED_DOCS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported document type"
        )

    # Validate filename and extension
    original_name = Path(file.filename or "").name

    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Read and validate file size
    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB limit"
        )

    # Check PDF signature
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF"
        )

    # Validate optional expiry date
    parsed_expiry = None

    if expiry_date.strip():
        try:
            parsed_expiry = date.fromisoformat(expiry_date)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Expiry date must use YYYY-MM-DD format"
            )

    # Create submission-specific folder
    submission_dir = UPLOAD_DIR / submission_id
    submission_dir.mkdir(parents=True, exist_ok=True)

    # Generate a unique stored filename
    safe_name = re.sub(
        r"[^A-Za-z0-9._-]",
        "_",
        original_name
    ).lstrip(".")

    if not safe_name:
        safe_name = "document.pdf"

    stored_name = f"{doc_type}_{uuid.uuid4().hex[:8]}_{safe_name}"
    file_path = submission_dir / stored_name

    # Save file
    file_path.write_bytes(content)

    # Return metadata for the evaluation request
    return {
        "message": "Document uploaded successfully",
        "submission_id": submission_id,
        "doc_type": doc_type,
        "filename": stored_name,
        "name_on_document": name_on_document.strip() or None,
        "expiry_date": (
            parsed_expiry.isoformat()
            if parsed_expiry else None
        )
    }


def verify_uploaded_documents(sub: VendorSubmission):
    """
    Verify that every document listed in the submission
    actually exists in the correct upload directory.
    """

    submission_dir = (UPLOAD_DIR / sub.submission_id).resolve()

    for document in sub.documents:

        filename = document.filename

        # Reject empty filenames and directory traversal attempts.
        if not filename or Path(filename).name != filename:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid filename for {document.doc_type}"
            )

        file_path = (submission_dir / filename).resolve()

        # Ensure the file belongs to this submission's directory.
        if file_path.parent != submission_dir:
            raise HTTPException(
                status_code=400,
                detail="Invalid document file path"
            )

        # Ensure the file actually exists.
        if not file_path.is_file():
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Document '{filename}' was not uploaded. "
                    "Please upload the file before evaluation."
                )
            )

        # Ensure the file is a PDF.
        if file_path.suffix.lower() != ".pdf":
            raise HTTPException(
                status_code=400,
                detail=f"Document '{filename}' is not a PDF"
            )

# -----------------------------
# VENDOR EVALUATION ENDPOINT
# -----------------------------

@app.post("/evaluate")

@app.post("/evaluate")
def evaluate_vendor(sub: VendorSubmission):

    # Step 1: Verify that submitted documents exist.
    verify_uploaded_documents(sub)

    # Step 2: Run all business validation rules.
    decision = evaluate(sub)

    # Step 3: Generate vendor communication if needed.
    if decision.status.value != "approved":

        try:
            decision.vendor_message = vendor_message(
                decision, sub
            )

        except Exception:
            decision.vendor_message = fallback_message(
                decision, sub
            )

    # Step 4: Create audit log.
    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%f")

    log_data = {
        "submission": sub.model_dump(mode="json"),
        "decision": decision.model_dump(mode="json")
    }

    filename = f"{sub.submission_id}_{timestamp}.json"

    (LOG_DIR / filename).write_text(
        json.dumps(log_data, indent=2),
        encoding="utf-8"
    )

    return decision


    decision = evaluate(sub)

    if decision.status.value != "approved":

        try:
            decision.vendor_message = vendor_message(
                decision, sub
            )

        except Exception:
            decision.vendor_message = fallback_message(
                decision, sub
            )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S%f")

    log_data = {
        "submission": sub.model_dump(mode="json"),
        "decision": decision.model_dump(mode="json")
    }

    filename = f"{sub.submission_id}_{timestamp}.json"

    (LOG_DIR / filename).write_text(
        json.dumps(log_data, indent=2),
        encoding="utf-8"
    )

    return decision