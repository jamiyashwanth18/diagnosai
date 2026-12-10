"""Error codes: one constant-returning function per error an endpoint can return.

A function, not a shared `HTTPException` instance, so each call raises a value nobody
else is holding onto, and every message stays in one place other agents can read.
"""

from fastapi import HTTPException, status


def patient_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "No patient was found with that id.")


def reason_required() -> HTTPException:
    return HTTPException(
        status.HTTP_400_BAD_REQUEST, "A reason is required to record this decision."
    )


def fhir_resource_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "No FHIR resource was found with that id.")


def unsupported_resource_type() -> HTTPException:
    return HTTPException(
        status.HTTP_400_BAD_REQUEST,
        "That resource type is not one of the supported FHIR R4 resource types.",
    )


def invalid_ingest_format() -> HTTPException:
    return HTTPException(
        status.HTTP_400_BAD_REQUEST,
        "The uploaded bundle is not a valid FHIR R4 bundle.",
    )


def invalid_claims_format() -> HTTPException:
    return HTTPException(
        status.HTTP_400_BAD_REQUEST,
        "The uploaded claims file is not a valid claims format.",
    )


def ingest_job_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "No ingest job was found with that id.")


def invalid_invite_link() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "That invite link is not valid.")


def llm_credential_missing() -> HTTPException:
    return HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "No LLM API credential is configured, so signal extraction cannot run.",
    )


def patient_not_flagged() -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        "This patient is not currently flagged, so no workup outcome can be recorded.",
    )


def invite_token_not_authorized_for_patient() -> HTTPException:
    return HTTPException(
        status.HTTP_403_FORBIDDEN,
        "That invite token is not authorized to share this patient's case.",
    )


def visit_prep_not_ready() -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT,
        "The visit-prep sheet is not ready yet, so this case cannot be shared.",
    )


def share_token_not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "No share link was found with that token.")
