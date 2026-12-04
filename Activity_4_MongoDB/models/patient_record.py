"""
Activity 4 - Patient document model (schema, validation, synthetic data).

Documents follow a MongoDB-style flexible schema; PATIENT_SCHEMA documents the
contract, `validate()` enforces it before insert (bad documents are rejected
and reported), `build_patient()` generates deterministic test data.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

PATIENT_SCHEMA = {
    "collection": "patients",
    "required": [
        "patient_id", "name", "age", "gender", "ward", "diagnosis",
        "doctor", "admission_date", "length_of_stay", "bill_amount",
        "payment_status",
    ],
    "fields": {
        "patient_id": "string (unique, e.g. PT-0001)",
        "name": "string",
        "age": "int 0-120",
        "gender": "string in [F, M, X]",
        "ward": "string in [ICU, Cardiology, General, Pediatrics, Emergency]",
        "diagnosis": "list[string] (MongoDB array field)",
        "doctor": "string",
        "admission_date": "ISO-8601 date string",
        "discharge_date": "ISO-8601 date string | null (active patient)",
        "length_of_stay": "int days >= 0",
        "bill_amount": "float >= 0",
        "payment_status": "string in [paid, pending, insurance]",
        "allergies": "list[string]",
        "tags": "list[string]",
    },
}

WARDS = ["ICU", "Cardiology", "General", "Pediatrics", "Emergency"]
DIAGNOSES = [
    "Pneumonia", "Appendicitis", "Fracture", "Diabetes", "Hypertension",
    "Myocardial Infarction", "Asthma", "Sepsis", "Migraine", "Dehydration",
]
DOCTORS = [
    "Dr. Alvarez", "Dr. Chen", "Dr. Okafor", "Dr. Novak", "Dr. Patel",
    "Dr. Rossi", "Dr. Tanaka", "Dr. Weber",
]
FIRST_NAMES = ["Ava", "Liam", "Noah", "Mia", "Ethan", "Zara", "Omar", "Ines",
               "Kai", "Lena", "Ravi", "Sofia", "Hugo", "Nadia", "Ivan", "Emma"]
LAST_NAMES = ["Silva", "Khan", "Muller", "Rossi", "Sato", "Dubois", "Ivanov",
              "Nguyen", "Garcia", "Olsen", "Haddad", "Petrov"]
ALLERGIES = ["penicillin", "latex", "peanuts", "iodine", "aspirin", "none"]

GENDERS = ["F", "M", "X"]
PAYMENT_STATUSES = ["paid", "pending", "insurance"]


def validate(record: dict) -> list[str]:
    """Return a list of validation errors (empty list == valid document)."""
    errors: list[str] = []
    for field in PATIENT_SCHEMA["required"]:
        if field not in record or record[field] in (None, ""):
            errors.append(f"missing required field '{field}'")
    age = record.get("age")
    if age is not None and (not isinstance(age, int) or not 0 <= age <= 120):
        errors.append(f"age must be an int in [0,120], got {age!r}")
    if "ward" in record and record["ward"] not in WARDS:
        errors.append(f"ward must be one of {WARDS}")
    if "payment_status" in record and record["payment_status"] not in PAYMENT_STATUSES:
        errors.append("payment_status must be paid|pending|insurance")
    if "diagnosis" in record and not isinstance(record["diagnosis"], list):
        errors.append("diagnosis must be a list (MongoDB array field)")
    if "bill_amount" in record:
        try:
            if float(record["bill_amount"]) < 0:
                errors.append("bill_amount must be >= 0")
        except (TypeError, ValueError):
            errors.append("bill_amount must be numeric")
    if "length_of_stay" in record:
        try:
            if float(record["length_of_stay"]) < 0:
                errors.append("length_of_stay must be >= 0")
        except (TypeError, ValueError):
            errors.append("length_of_stay must be numeric")
    for field in ("allergies", "tags"):
        if field in record and not isinstance(record[field], list):
            errors.append(f"{field} must be a list")
    return errors


def build_patient(index: int, rng: random.Random) -> dict:
    """Deterministic synthetic patient document #index (1-based)."""
    admission = date(2026, 1, 1) + timedelta(days=rng.randint(0, 270))
    los = rng.choices([1, 2, 3, 4, 5, 7, 10, 14, 21], weights=[14, 18, 17, 14, 11, 9, 7, 6, 4])[0]
    active = rng.random() < 0.25
    discharge = None if active else admission + timedelta(days=los)
    age = int(rng.triangular(1, 92, 47))
    n_diag = rng.choices([1, 2, 3], weights=[62, 30, 8])[0]
    diagnosis = rng.sample(DIAGNOSES, n_diag)

    record = {
        "patient_id": f"PT-{index:04d}",
        "name": f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
        "age": age,
        "gender": rng.choices(GENDERS, weights=[49, 49, 2])[0],
        "ward": rng.choices(WARDS, weights=[16, 22, 34, 12, 16])[0],
        "diagnosis": diagnosis,
        "doctor": rng.choice(DOCTORS),
        "admission_date": admission.isoformat(),
        "discharge_date": discharge.isoformat() if discharge else None,
        "length_of_stay": 0 if active else los,
        "bill_amount": round(rng.uniform(420, 48000), 2),
        "payment_status": rng.choices(PAYMENT_STATUSES, weights=[54, 24, 22])[0],
        "allergies": rng.sample(ALLERGIES[:-1], rng.randint(0, 2)),
        "tags": ["reviewed"] if rng.random() < 0.35 else [],
    }
    return record


def build_patients(count: int = 300, seed: int = 21) -> list[dict]:
    rng = random.Random(seed)
    return [build_patient(i, rng) for i in range(1, count + 1)]


def age_band(age: int) -> str:
    if age < 18:
        return "0-17"
    if age < 35:
        return "18-34"
    if age < 50:
        return "35-49"
    if age < 65:
        return "50-64"
    if age < 80:
        return "65-79"
    return "80+"
