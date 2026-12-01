from presidio_analyzer import analyzer_engine
from presidio_anonymizer import anonymizer_engine

# Initialize once when this module is imported.
analyzer = analyzer_engine()
anonymizer = anonymizer_engine()

PII_ENTITIES = [
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
    "IBAN_CODE",
    "IP_ADDRESS",
    "LOCATION",
    "DATE_TIME",
]

def redact_pii(text: str) -> str:
    """
    Detect and replace common PII entities in text.
    """

    if not text:
        return text

    results = analyzer.analyze(
        text=text,
        language="en",
        entities=PII_ENTITIES
    )

    anonymized = anonymizer.anonymize(
        text=text,
        analyzer_results = results
    )

    return anonymized.text