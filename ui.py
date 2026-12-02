
import httpx
import streamlit as st
from datetime import date

st.set_page_config(
    page_title="Vendor Onboarding",
    page_icon="🏢",
    layout="wide"
)

import os

try:
    API_BASE_URL = st.secrets["API_BASE_URL"]
except Exception:
    API_BASE_URL = os.getenv(
        "API_BASE_URL",
        "http://127.0.0.1:8000"
    )

API_BASE_URL = API_BASE_URL.rstrip("/")
EVALUATE_URL = f"{API_BASE_URL}/evaluate"

st.title("🏢 Vendor Onboarding Portal")
st.write("Submit vendor details and supporting documents for automated verification.")
st.divider()


# --------------------------------------------------
# 1. VENDOR SUBMISSION FORM
# --------------------------------------------------

with st.form("vendor_form"):

    st.header("1. Company Information")

    col1, col2 = st.columns(2)

    with col1:
        submission_id = st.text_input(
            "Submission ID",
            value="VEND-2026-006"
        )

        company_name = st.text_input("Company Name")

        country = st.text_input(
            "Country Code",
            value="IN"
        )

    with col2:
        registration_number = st.text_input("Registration Number")
        tax_id = st.text_input("Tax ID")

    st.divider()

    st.header("2. Contact Information")

    col1, col2 = st.columns(2)

    with col1:
        contact_name = st.text_input("Contact Person")

    with col2:
        contact_email = st.text_input("Contact Email")

    st.divider()

    st.header("3. Bank Information")

    col1, col2 = st.columns(2)

    with col1:
        bank_name = st.text_input("Bank Name")

        bank_country = st.text_input(
            "Bank Country Code",
            value="IN"
        )

        account_holder_name = st.text_input("Account Holder Name")

    with col2:
        account_number = st.text_input("Account Number")
        ifsc = st.text_input("IFSC")
        iban = st.text_input("IBAN")
        routing_number = st.text_input("Routing Number")

    st.divider()

    st.header("4. Upload Supporting Documents")

    st.caption("Upload PDF files. You can submit a partial set of documents.")

    tax_file = st.file_uploader(
        "Tax Certificate",
        type=["pdf"],
        key="tax_certificate"
    )

    bank_file = st.file_uploader(
        "Bank Proof",
        type=["pdf"],
        key="bank_proof"
    )

    incorporation_file = st.file_uploader(
        "Incorporation Certificate",
        type=["pdf"],
        key="incorporation_cert"
    )

    st.divider()

    st.subheader("Document Details")

    document_name = st.text_input(
        "Name appearing on documents"
    )

    expiry_date = st.date_input(
        "Document expiry date",
        value=date(2028, 12, 31)
    )

    submitted = st.form_submit_button(
        "Evaluate Vendor",
        type="primary",
        use_container_width=True
    )


# --------------------------------------------------
# 2. UPLOAD FILES AND EVALUATE VENDOR
# --------------------------------------------------

if submitted:

    required_fields = [
        submission_id,
        company_name,
        country,
        tax_id,
        contact_email,
        bank_name,
        bank_country,
        account_holder_name
    ]

    if not all(required_fields):
        st.error("Please fill in all required vendor fields.")

    else:

        # Map each uploaded file to its document type.
        selected_files = {
            "tax_certificate": tax_file,
            "bank_proof": bank_file,
            "incorporation_cert": incorporation_file
        }

        documents = []

        try:

            with st.spinner("Uploading documents and evaluating vendor..."):

                # Upload each selected PDF.
                for doc_type, uploaded_file in selected_files.items():

                    # Skip documents that the user did not upload.
                    if uploaded_file is None:
                        continue

                    upload_url = (
                        f"{API_BASE_URL}/upload/{submission_id}"
                    )

                    upload_response = httpx.post(
                        upload_url,

                        data={
                            "doc_type": doc_type,
                            "name_on_document": document_name,
                            "expiry_date": expiry_date.isoformat()
                        },

                        files={
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                "application/pdf"
                            )
                        },

                        timeout=60
                    )

                    upload_response.raise_for_status()

                    upload_result = upload_response.json()

                    # Keep only the fields expected by VendorSubmission.
                    documents.append({
                        "doc_type": upload_result["doc_type"],
                        "filename": upload_result["filename"],
                        "name_on_document": upload_result["name_on_document"],
                        "expiry_date": upload_result["expiry_date"]
                    })

                # Prepare vendor data after successful uploads.
                vendor_data = {
                    "submission_id": submission_id,
                    "company_name": company_name,
                    "country": country,
                    "registration_number": registration_number,
                    "tax_id": tax_id,
                    "contact_name": contact_name,
                    "contact_email": contact_email,
                    "bank_name": bank_name,
                    "bank_country": bank_country,
                    "account_holder_name": account_holder_name,
                    "account_number": account_number,
                    "iban": iban,
                    "ifsc": ifsc,
                    "routing_number": routing_number,
                    "documents": documents
                }

                # Send vendor details and uploaded document metadata
                # to the evaluation endpoint.
                response = httpx.post(
                    EVALUATE_URL,
                    json=vendor_data,
                    timeout=60
                )

                response.raise_for_status()

                result = response.json()

                st.session_state["result"] = result

            st.success("Vendor evaluation completed successfully!")

        except httpx.ConnectError:
            st.error(
                "Cannot connect to the FastAPI server. "
                "Make sure your backend is running."
            )

        except httpx.HTTPStatusError as e:
            st.error(
                f"API returned {e.response.status_code}: "
                f"{e.response.text}"
            )

        except httpx.RequestError as e:
            st.error(f"Request error: {e}")

        except Exception as e:
            st.error(f"Unexpected error: {e}")


# --------------------------------------------------
# 3. DISPLAY EVALUATION RESULT
# --------------------------------------------------

if "result" in st.session_state:

    result = st.session_state["result"]

    st.divider()
    st.header("Vendor Evaluation Result")

    status = result.get("status", "").lower()

    if status == "approved":
        st.success("VENDOR APPROVED")

    elif status == "pending":
        st.warning("VENDOR APPROVAL PENDING")

    elif status == "rejected":
        st.error("VENDOR REJECTED")

    col1, col2 = st.columns(2)

    col1.metric(
        "Submission ID",
        result.get("submission_id", "N/A")
    )

    col2.metric(
        "Final Status",
        status.upper()
    )

    st.info(result.get("summary", ""))

    st.subheader("Rule Validation Results")

    for rule in result.get("results", []):

        outcome = rule.get("outcome", "").lower()

        if outcome == "pass":
            icon = "✅"

        elif outcome == "fail":
            icon = "❌"

        elif outcome == "pending":
            icon = "⚠️"

        else:
            icon = "⏭️"

        with st.expander(
            f"{icon} {rule['rule_id']} — {outcome.upper()}"
        ):

            st.write(rule.get("message", ""))

            if rule.get("fields"):
                st.write(
                    "Affected fields:",
                    rule["fields"]
                )

            if rule.get("action_needed"):
                st.warning(rule["action_needed"])

            if rule.get("llm_assisted"):
                st.caption("LLM-assisted evaluation")

    st.subheader("Actions Needed")

    actions = result.get("actions_needed", [])

    if actions:
        for action in actions:
            st.warning(action)

    else:
        st.success("No additional action required.")

    st.subheader("Vendor Communication")

    message = result.get("vendor_message")

    if message:
        st.text_area(
            "Generated Message",
            value=message,
            height=180
        )

    else:
        st.info("No vendor message generated.")

    with st.expander("View Raw API Response"):
        st.json(result)
