from django.core.validators import RegexValidator

# Bangladeshi mobile number: 11 digits starting with 013-019, e.g. 01712345678
bd_phone_validator = RegexValidator(
    regex=r"^01[3-9]\d{8}$",
    message="Enter an 11-digit Bangladeshi mobile number, e.g. 01712345678.",
)
