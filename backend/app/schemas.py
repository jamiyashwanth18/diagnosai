"""Pydantic request and response models.

One pair per entity in the approved data model, plus the placeholder every
generated route returns until it has been implemented. Every model is an ApiModel,
so its JSON uses camelCase names (app/api_model.py).
"""

from datetime import datetime
from typing import Literal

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


class CriteriaResultOut(ApiModel):
    """One ASAS/SPARTAN criterion the scoring engine evaluated for a patient, and
    whether it was met or missing (AC-035). `source_id` links this flag to the
    specific source record it came from, for 100% of flags (AC-038, NFR-012).
    """

    criterion: str
    met: bool
    source_id: str | None = None


class EvidenceItemOut(ApiModel):
    """One evidence item for or against the axSpA flag (AC-036), linked to the
    specific source record it came from (AC-038, NFR-012).
    """

    description: str
    source_id: str | None = None


class ConflictingLabelOut(ApiModel):
    """A conflicting label on the patient's record (e.g. fibromyalgia, anxiety) that
    may look like axSpA, named alongside why it may not fully explain the findings
    (AC-037), and linked to the specific source record it came from (AC-038).
    """

    label: str
    explanation: str
    source_id: str | None = None


class ScoreTriggerResponse(ApiModel):
    """The score_result produced by the rules-plus-model engine (AC-033, AC-034): a
    single tier, taken from High, Moderate, Low or Insufficient history, with the
    criteria_result list that supports it (AC-035), the evidence for and against the
    flag (AC-036), and any conflicting labels found on the record (AC-037).
    """

    triggered: bool = True
    tier: str
    criteria: list[CriteriaResultOut] = []
    evidence_for: list[EvidenceItemOut] = []
    evidence_against: list[EvidenceItemOut] = []
    conflicting_labels: list[ConflictingLabelOut] = []


class WorkupItemOut(ApiModel):
    item: str
    reason: str


class CaseSummaryResponse(ApiModel):
    """The one-page case summary (US-022): the top card's tier and top evidence,
    linked to source (AC-054), plus evidence for/against, named conflicting labels
    and the ASAS/SPARTAN criteria met/missing, one click away (AC-055).
    """

    # Null when the patient has not yet been scored (AC-035): no tier or criteria
    # list is shown until POST /patients/{id}/score has run.
    tier: str | None = None
    reason: str | None = None
    criteria: list[CriteriaResultOut] = []
    top_evidence: list[EvidenceItemOut] = []
    evidence_for: list[EvidenceItemOut] = []
    evidence_against: list[EvidenceItemOut] = []
    conflicting_labels: list[ConflictingLabelOut] = []
    suggested_workup: list[WorkupItemOut] = []


class WorklistRow(ApiModel):
    patient_id: str
    tier: str
    reason: str
    history_link: str
    # How much history is reachable for this patient (AC-051), e.g. "9 years, 4 sources".
    # Default kept until the worklist logic populates it per patient.
    history_reachable: str = ""


class WorklistResponse(ApiModel):
    rows: list[WorklistRow]
    insufficient_history: list[WorklistRow]
    page: int
    page_size: int
    total: int


DecisionValue = Literal["agree", "disagree", "need_more_info"]
"""The only decision values a clinician may record (AC-058): agree, disagree or need
more info. Any other value is rejected by request validation before it reaches the
service layer."""


class DecisionRequest(ApiModel):
    decision: DecisionValue
    reason: str


class DecisionResponse(ApiModel):
    decision: DecisionValue | None = None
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


class WorkupOutcomeRequest(ApiModel):
    """The negative workup outcome (HLA-B27, CRP, MRI) a clinician records for a
    previously flagged patient (AC-043); all three results are required.
    """

    hla_b27: str
    crp: str
    mri: str


class PersonaOut(ApiModel):
    """A synthetic persona an invite link offers, with the patient it leads to."""

    persona_id: str
    label: str
    patient_id: str


class InvitePersonasResponse(ApiModel):
    personas: list[PersonaOut]


class ShareRequest(ApiModel):
    """The invite token the patient's own session is scoped to (AC-030); the share
    service refuses to create a link for a persona this token is not bound to.
    """

    invite_token: str


class ShareResponse(ApiModel):
    """The shareable link and QR payload issued for a persona's case (AC-030)."""

    share_url: str
    qr_payload: str


class SharedCaseResponse(CaseSummaryResponse):
    """What an authenticated clinician reaches by resolving a share token (AC-031):
    the persona's case summary, with the persona it belongs to.
    """

    persona_id: str


class OdysseyStepOut(ApiModel):
    """One step of the 'what happened' or 'with the copilot' odyssey story (AC-063)."""

    date: datetime | None = None
    description: str
    source: str | None = None


class ConnectedFactOut(ApiModel):
    """A fact the copilot surfaced as connected across providers that nobody had
    connected before (AC-064), named with the provider it came from.
    """

    description: str
    provider: str
    source_id: str | None = None


class OdysseyReplayResponse(ApiModel):
    """The side-by-side replay of 'what happened' versus 'with the copilot' for a
    scripted persona (AC-063), with the lead time gained and the cross-provider
    facts nobody had connected before the copilot (AC-064).
    """

    what_happened: list[OdysseyStepOut] = []
    with_copilot: list[OdysseyStepOut] = []
    lead_time: str = ""
    connected_facts: list[ConnectedFactOut] = []


class LeadTimeMetricsOut(ApiModel):
    """Lead-time metrics computed over the scored labeled cohort (AC-066): how long,
    on average, scoring takes to flag a true axSpA case ahead of its historical
    diagnosis date.
    """

    cohort_size: int
    average_lead_time_days: float
    median_lead_time_days: float


class FlagTraceabilityMetricsOut(ApiModel):
    """Flag-traceability metrics computed over the scored labeled cohort (AC-066): how
    many flags trace back to a specific source record (AC-038, NFR-012).
    """

    flagged_count: int
    traceable_flag_count: int
    traceable_flag_rate: float


class CohortMetricsResponse(ApiModel):
    """The lead-time and flag-traceability metrics seen when opening the metrics
    view, computed over the scored labeled metrics cohort (AC-066).
    """

    cohort_id: str
    lead_time: LeadTimeMetricsOut
    flag_traceability: FlagTraceabilityMetricsOut


class UserCreate(ApiModel):
    email: str
    role: str


class UserRead(ApiModel):
    id: str
    email: str
    role: str
