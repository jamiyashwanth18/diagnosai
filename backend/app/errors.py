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
