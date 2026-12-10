"""Pydantic request and response models.

One pair per entity in the approved data model, plus the placeholder every
generated route returns until it has been implemented. Every model is an ApiModel,
so its JSON uses camelCase names (app/api_model.py).
"""

from datetime import datetime

from app.api_model import ApiModel


class IntakeSubmitRequest(ApiModel):
    """The one-question-per-screen intake's five required topics (AC-023), submitted in
    one call once the patient has answered every screen. Any other field the client
    sends (such as a "why we ask" explanation shown on-screen) is ignored, not stored.
    """

    stiffness: str
    night_pain: str
    nsaid_response: str
    family_history: str
    body_map: str


class IntakeSubmitResponse(ApiModel):
    saved: bool = True


class TimelineItemOut(ApiModel):
    date: datetime
    source: str
    summary: str
    question: str | None = None
    answer: str | None = None


class TimelineResponse(ApiModel):
    timeline: list[TimelineItemOut]


class TimelineGapOut(ApiModel):
    """A visible gap in reachable history: no record, claim or intake answer falls
    between these two dates (AC-020).
    """

    start: datetime
    end: datetime


class ScoreTriggerResponse(ApiModel):
    triggered: bool = True
    tier: str


class EvidenceItemOut(ApiModel):
    description: str
    source_id: str | None = None


class WorkupItemOut(ApiModel):
    item: str
    reason: str


class CaseSummaryResponse(ApiModel):
    tier: str
    reason: str
    top_evidence: list[EvidenceItemOut]
    suggested_workup: list[WorkupItemOut]


class WorklistRow(ApiModel):
    patient_id: str
    tier: str
    reason: str
    history_link: str


class WorklistResponse(ApiModel):
    rows: list[WorklistRow]
    insufficient_history: list[WorklistRow]
    page: int
    page_size: int
    total: int


class DecisionRequest(ApiModel):
    decision: str
    reason: str


class DecisionResponse(ApiModel):
    decision: str | None = None
    reason: str | None = None
    created_at: datetime | None = None


class FhirResourceOut(ApiModel):
    """A stored canonical FHIR R4 resource, with the source tag it was read back with."""

    id: str
    patient_id: str
    resource_type: str
    source: str
    data: dict
    created_at: datetime


class ExtractedSignalOut(ApiModel):
    """One signal the LLM extraction service pulled from a report or note's free
    text, linked back to the FhirResource it came from (AC-060)."""

    id: str
    patient_id: str
    fhir_resource_id: str
    description: str
    created_at: datetime


class StubResponse(ApiModel):
    """What a generated route returns until someone implements it.

    A stub that returns a typed body rather than raising keeps the service
    startable and its OpenAPI document complete, so the frontend can be built
    against the agreed shape while the handlers are still being written.
    """

    endpoint: str
    status: str = "not_implemented"
    detail: str = "Scaffolded from the approved API spec; no behaviour yet."


class PersonaOut(ApiModel):
    """A synthetic persona an invite link offers, with the patient it leads to."""

    persona_id: str
    label: str
    patient_id: str


class InvitePersonasResponse(ApiModel):
    personas: list[PersonaOut]


class UserCreate(ApiModel):
    email: str
    role: str


class UserRead(ApiModel):
    id: str
    email: str
    role: str
