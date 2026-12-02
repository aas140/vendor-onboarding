# vendor-onboarding

Principle: 

    Fixable problems → PENDING

    Fraud or compliance red flags → REJECTED

    Everything clean → APPROVED.

# Vendor Onboarding Automation System

An AI-assisted vendor onboarding system that automates the initial verification of vendor submissions using predefined validation rules and LLM-assisted processing.

## Problem Statement

Vendor onboarding involves collecting and verifying company details, tax information, banking details, and compliance documents. Manual verification is time-consuming and prone to errors such as missing documents, invalid tax IDs, inconsistent company names, and duplicate vendor registrations.

This project aims to streamline the process by automating validation, identifying issues, and generating follow-up communication for vendors.

## Features

- **Vendor Submission:** Collects company, contact, tax, and banking information through a Streamlit interface.
- **Document Upload:** Accepts PDF files for tax certificates, bank proofs, and incorporation certificates.
- **Automated Validation:** Executes 10 predefined rules to identify missing, invalid, or inconsistent information.
- **Country-Specific Tax Validation:** Checks tax ID formats based on supported country codes.
- **Bank Detail Validation:** Checks supported banking identifiers such as IFSC and routing numbers.
- **Name Matching:** Uses fuzzy matching and LLM assistance for borderline company-name comparisons.
- **Document Checks:** Validates required document types, document names, and expiry dates.
- **Compliance Checks:** Flags configured blocklisted company names and high-risk countries.
- **Duplicate Detection:** Checks tax IDs against a mock vendor database.
- **AI-Assisted Communication:** Generates vendor-facing messages explaining issues and required corrections, with a fallback message if the LLM is unavailable.
- **Audit Logging:** Stores vendor submissions and evaluation results as JSON files.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | Streamlit |
| Data Validation | Pydantic |
| AI Integration | LLM API |
| HTTP Requests | HTTPX |
| Document Upload | FastAPI UploadFile |
| Storage | Local filesystem and JSON logs |

## Validation Rules

| Rule | Description |
|---|---|
| R01 | Required field validation |
| R02 | Required document validation |
| R03 | Tax ID format validation |
| R04 | Bank detail validation |
| R05 | Company and account-holder name matching |
| R06 | Document name matching |
| R07 | Document expiry validation |
| R08 | Data consistency checks |
| R09 | Compliance and blocklist checks |
| R10 | Duplicate tax ID detection |

## Project Structure

```text
vendor-onboarding/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── rules.py
│   ├── engine.py
│   ├── llm.py
│   └── api.py
│
├── samples/
├── tests/
├── logs/
├── uploads/
│
├── ui.py
├── run_cli.py
├── requirements.txt
└── README.md
```

## Setup and Execution

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd vendor-onboarding
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the LLM API key

Set the API key required by your `app/llm.py` implementation in your environment or `.env` file.

### 5. Start the FastAPI backend

```bash
uvicorn app.api:app --reload
```

API documentation: `http://127.0.0.1:8000/docs`

### 6. Start the Streamlit frontend

Open another terminal and run:

```bash
streamlit run ui.py
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload/{submission_id}` | Uploads and stores a vendor PDF document |
| POST | `/evaluate` | Evaluates vendor information and returns an onboarding decision |

## Evaluation Outcomes

Individual validation rules can return:

- **PASS:** Validation successful.
- **PENDING:** Information is missing or requires further review.
- **FAIL:** A validation condition has failed.
- **SKIP:** Validation could not be performed.

The final vendor decision can be:

- **APPROVED:** All required validations have passed.
- **PENDING:** Additional information or review is required.
- **REJECTED:** A configured rejection condition has been triggered.

## Limitations

- Tax ID and banking checks validate formats, not real-world authenticity.
- Compliance screening uses configured sample data rather than live external databases.
- Duplicate detection uses a mock vendor database.
- PDF uploads are checked for basic file validity; document contents are not independently verified using OCR.
- Vendor submissions and audit logs are stored locally rather than in a production database.

## Future Enhancements

- OCR and automatic extraction of information from supporting documents.
- Integration with real vendor and compliance databases.
- Persistent database storage.
- Procurement dashboard with human review and approval.
- Secure authentication and cloud deployment.

## Conclusion

The project demonstrates how rule-based validation and LLM-assisted processing can reduce manual effort in vendor onboarding. It provides a structured workflow for collecting vendor information, checking submissions, identifying inconsistencies, generating follow-up communication, and maintaining evaluation records. 