REQUIRED_FIELDS = ["company_name", "country", "tax_id", "contact_email",
                   "bank_name", "bank_country", "account_holder_name"]

REQUIRED_DOCS = ["tax_certificate", "bank_proof", "incorporation_cert"]

TAX_ID_PATTERNS = {
    "IN": r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$",   # GSTIN
    "US": r"^\d{2}-?\d{7}$",                                 # EIN
    "GB": r"^GB(\d{9}|\d{12})$",                             # VAT
    "DE": r"^DE\d{9}$",                                      # VAT
}

BANK_SCHEME = {
    "IN": "ifsc",
    "US": "routing",
    "GB": "iban", "DE": "iban", "FR": "iban", "NL": "iban",
}

IFSC_PATTERN = r"^[A-Z]{4}0[A-Z0-9]{6}$"
US_ROUTING_PATTERN = r"^\d{9}$"

LEGAL_SUFFIXES = {"pvt", "private", "ltd", "limited", "llc", "inc", "incorporated",
                  "gmbh", "corp", "corporation", "co", "llp", "plc", "sa", "bv"}

NAME_MATCH_PASS = 90      # >= pass
NAME_MATCH_FAIL = 50      # <  hard fail (unrelated names)

# Stored in NORMALIZED form (lowercase, no legal suffixes)
BLOCKLIST_NAMES = {"shell trading", "globex fraud"}
HIGH_RISK_COUNTRIES = {"KP", "IR", "SY"}
FREE_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com"}

# Mock vendor master DB: tax_id -> account number
EXISTING_VENDORS = {"27AABCU9603R1ZX": "50100123456789"}