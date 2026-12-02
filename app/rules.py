import re
from datetime import date
from rapidfuzz import fuzz
from .models import *
from .config import *
from .llm import judge_names

RULES = []
def rule(fn):
    RULES.append(fn)
    return fn

def res(
    rule_id,
    outcome,
    msg,
    fields=None,
    action=None,
    llm_assisted=False
):
    return RuleResult(
        rule_id=rule_id,
        outcome=outcome,
        message=msg,
        fields=fields or [],
        action_needed=action,
        llm_assisted=llm_assisted
    )

def normalize_name(name: str) -> str:
    name = re.sub(r"[^\w\s]", " ", name.lower())
    return " ".join(t for t in name.split() if t not in LEGAL_SUFFIXES)

# required fields
@rule
def r_required_fields(s: VendorSubmission):
    missing = [f for f in REQUIRED_FIELDS if not getattr(s, f)]
    if missing:
        return res("R01_REQUIRED_FIELDS", Outcome.PENDING,
                   f"Missing required fields: {', '.join(missing)}", missing,
                   f"Please provide: {', '.join(missing)}")
    return res("R01_REQUIRED_FIELDS", Outcome.PASS, "All required fields present")


# required documents

@rule
def r_required_docs(s: VendorSubmission):
    have = {d.doc_type for d in s.documents}
    missing = [d for d in REQUIRED_DOCS if d not in have]
    if missing:
        return res("R02_REQUIRED_DOCS", Outcome.PENDING,
                   f"Missing documents: {', '.join(missing)}", ["documents"],
                   f"Please upload: {', '.join(missing)}")
    return res("R02_REQUIRED_DOCS", Outcome.PASS, "All required documents attached")

# Tax ID format

@rule
def r_tax_id_format(s: VendorSubmission):
    if not (s.tax_id and s.country):
        return res("R03_TAX_ID_FORMAT", Outcome.SKIP, "Tax ID or country missing")
    pattern = TAX_ID_PATTERNS.get(s.country.upper())
    if not pattern:
        return res("R03_TAX_ID_FORMAT", Outcome.PENDING,
                   f"No validation rule for country {s.country}; manual review", ["tax_id"])
    if re.match(pattern, s.tax_id.replace(" ", "").upper()):
        return res("R03_TAX_ID_FORMAT", Outcome.PASS, f"Tax ID matches {s.country} format")
    return res("R03_TAX_ID_FORMAT", Outcome.PENDING,
               f"Tax ID '{s.tax_id}' is not a valid {s.country} format", ["tax_id", "country"],
               f"Please re-check your tax ID. It does not match the {s.country} format.")

# Bank identifiers

def iban_valid(iban: str) -> bool:
    s = iban.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", s):
        return False
    rearranged = s[4:] + s[:4]
    digits = "".join(str(int(c, 36)) for c in rearranged)
    return int(digits) % 97 == 1

@rule
def r_bank_details(s: VendorSubmission):
    scheme = BANK_SCHEME.get((s.bank_country or "").upper())
    if not scheme:
        return res("R04_BANK_DETAILS", Outcome.SKIP, "Bank country missing or unsupported")
    if scheme == "iban":
        if not s.iban:
            return res("R04_BANK_DETAILS", Outcome.PENDING, "IBAN required but missing",
                       ["iban"], "Please provide your IBAN.")
        if not iban_valid(s.iban):
            return res("R04_BANK_DETAILS", Outcome.PENDING, "IBAN checksum failed",
                       ["iban"], "The IBAN provided is invalid. Please re-check it.")
        if not s.iban.replace(" ", "").upper().startswith(s.bank_country.upper()):
            return res("R04_BANK_DETAILS", Outcome.PENDING,
                       "IBAN country prefix differs from stated bank country",
                       ["iban", "bank_country"], "Please confirm your bank's country.")
    elif scheme == "ifsc":
        if not (s.account_number and s.ifsc and re.match(IFSC_PATTERN, s.ifsc.upper())):
            return res("R04_BANK_DETAILS", Outcome.PENDING,
                       "Account number or IFSC missing or malformed", ["account_number", "ifsc"],
                       "Please provide a valid account number and IFSC code.")
    elif scheme == "routing":
        if not (s.account_number and s.routing_number
                and re.match(US_ROUTING_PATTERN, s.routing_number)):
            return res("R04_BANK_DETAILS", Outcome.PENDING,
                       "Account or routing number missing or malformed",
                       ["account_number", "routing_number"],
                       "Please provide a valid account and 9-digit routing number.")
    return res("R04_BANK_DETAILS", Outcome.PASS, f"Bank details valid for scheme '{scheme}'")

# Account holder vs. company name

@rule
def r_holder_name(s: VendorSubmission):

    if not (s.company_name and s.account_holder_name):
        return res(
            "R05_HOLDER_NAME",
            Outcome.SKIP,
            "Names missing"
        )

    # Step 1: Normalize names
    a = normalize_name(s.company_name)
    b = normalize_name(s.account_holder_name)

    # Step 2: Calculate fuzzy matching score
    score = fuzz.token_set_ratio(a, b)

    detail = (
        f"'{s.company_name}' vs '{s.account_holder_name}' "
        f"(score {score:.0f})"
    )

    # Step 3: Strong match - PASS
    if score >= NAME_MATCH_PASS:

        return res(
            "R05_HOLDER_NAME",
            Outcome.PASS,
            f"Names match: {detail}"
        )

    # Step 4: Very low match - FAIL
    if score < NAME_MATCH_FAIL:

        return res(
            "R05_HOLDER_NAME",
            Outcome.FAIL,
            f"Account holder unrelated to company: {detail}",
            ["company_name", "account_holder_name"]
        )

    # Step 5: Borderline match - Ask LLM
    try:

        llm_result = judge_names(
            s.company_name,
            s.account_holder_name
        )

        verdict = llm_result.get("verdict", "").lower()
        reason = llm_result.get(
            "reason",
            "No explanation provided."
        )

        # LLM says both names represent the same entity
        if verdict == "same":

            return res(
                "R05_HOLDER_NAME",
                Outcome.PASS,
                f"Names accepted with LLM assistance: {detail}. "
                f"LLM reasoning: {reason}",
                llm_assisted=True
            )

        # LLM is uncertain or identifies a difference
        if verdict in ("possibly_same", "different"):

            return res(
                "R05_HOLDER_NAME",
                Outcome.PENDING,
                f"LLM could not establish a reliable name match: "
                f"{detail}. Reason: {reason}",
                ["company_name", "account_holder_name"],
                "Account holder name differs from company name. "
                "Please provide a bank letter explaining the difference.",
                llm_assisted=True
            )

        # Unexpected LLM response
        raise ValueError("Invalid LLM verdict")

    except Exception as e:

        # Never approve if LLM evaluation fails
        return res(
            "R05_HOLDER_NAME",
            Outcome.PENDING,
            f"LLM name verification unavailable: {detail}. "
            f"Error: {str(e)}",
            ["company_name", "account_holder_name"],
            "Please provide a bank letter explaining the difference."
        )
# Attached wrong doc

@rule
def r_doc_names(s: VendorSubmission):
    if not s.company_name or not s.documents:
        return res("R06_DOC_NAMES", Outcome.SKIP, "Company name or documents missing")
    target = normalize_name(s.company_name)
    bad = []
    for d in s.documents:
        if d.name_on_document:
            score = fuzz.token_set_ratio(target, normalize_name(d.name_on_document))
            if score < NAME_MATCH_PASS:
                bad.append((d, score))
    if bad:
        desc = "; ".join(f"{d.doc_type} is issued to '{d.name_on_document}' (score {sc:.0f})"
                         for d, sc in bad)
        return res("R06_DOC_NAMES", Outcome.PENDING,
                   f"Document name differs from company name: {desc}", ["documents"],
                   "Please upload documents issued in the registered company name: "
                   + ", ".join(d.doc_type for d, _ in bad))
    return res("R06_DOC_NAMES", Outcome.PASS, "Names on documents match company name")

# Doc expiry

@rule
def r_doc_expiry(s: VendorSubmission):
    expired = [d for d in s.documents if d.expiry_date and d.expiry_date < date.today()]
    if expired:
        types = ", ".join(d.doc_type for d in expired)
        return res("R07_DOC_EXPIRY", Outcome.PENDING, f"Expired documents: {types}",
                   ["documents"], f"Please upload a current version of: {types}")
    return res("R07_DOC_EXPIRY", Outcome.PASS, "No expired documents")

# Cross-field consistency

@rule
def r_consistency(s: VendorSubmission):
    issues, actions = [], []
    if s.country and s.bank_country and s.country.upper() != s.bank_country.upper():
        issues.append(f"company country ({s.country}) differs from bank country ({s.bank_country})")
        actions.append("Please confirm why your bank is in a different country than your company.")
    if s.tax_id and s.country:
        m = re.match(r"^[A-Za-z]{2}", s.tax_id)
        if m and m.group().upper() in TAX_ID_PATTERNS and m.group().upper() != s.country.upper():
            issues.append(f"tax ID prefix '{m.group().upper()}' does not match country {s.country}")
            actions.append("Please confirm your country and tax ID.")
    if s.contact_email and "@" in s.contact_email:
        domain = s.contact_email.split("@")[-1].lower()
        if domain in FREE_EMAIL_DOMAINS:
            issues.append(f"contact email uses a free provider ({domain})")
            actions.append("Please provide a company email address.")
    if issues:
        return res("R08_CONSISTENCY", Outcome.PENDING, "; ".join(issues),
                   ["country", "bank_country", "tax_id", "contact_email"], " ".join(actions))
    return res("R08_CONSISTENCY", Outcome.PASS, "Cross-field checks consistent")

# Compliance checks

@rule
def r_compliance(s: VendorSubmission):
    reasons = []
    if s.company_name and normalize_name(s.company_name) in BLOCKLIST_NAMES:
        reasons.append("vendor name is on the blocklist")
    for f in ("country", "bank_country"):
        v = getattr(s, f)
        if v and v.upper() in HIGH_RISK_COUNTRIES:
            reasons.append(f"{f} {v} is a high-risk jurisdiction")
    if reasons:
        return res("R09_COMPLIANCE", Outcome.FAIL, "; ".join(reasons).capitalize())
    return res("R09_COMPLIANCE", Outcome.PASS, "No compliance flags")

# Dupicate vendor check

@rule
def r_duplicate(s: VendorSubmission):
    if not s.tax_id:
        return res("R10_DUPLICATE", Outcome.SKIP, "Tax ID missing")
    tid = s.tax_id.replace(" ", "").upper()
    if tid not in EXISTING_VENDORS:
        return res("R10_DUPLICATE", Outcome.PASS, "No existing vendor with this tax ID")
    if s.account_number and s.account_number != EXISTING_VENDORS[tid]:
        return res("R10_DUPLICATE", Outcome.FAIL,
                   "Tax ID already registered with different bank details "
                   "(possible impersonation or bank-detail change fraud)")
    return res("R10_DUPLICATE", Outcome.PENDING,
               "Vendor already onboarded with this tax ID", ["tax_id"],
               "This vendor appears to already exist. Please contact procurement.")