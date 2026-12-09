# Data Model

<!-- sdlc:auto:start entities -->
### clinician

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| email | text | False | — | False |
| password_hash | text | False | — | False |
| is_active | boolean | False | — | False |
| created_at | timestamptz | False | — | False |

### session

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| token | text | True | — | False |
| clinician_id | uuid | False | clinician.id | False |
| created_at | timestamptz | False | — | False |
| last_active_at | timestamptz | False | — | False |
| expires_at | timestamptz | False | — | False |
| revoked | boolean | False | — | False |

### invite_link

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| token | text | True | — | False |
| is_valid | boolean | False | — | False |
| expires_at | timestamptz | False | — | True |
| created_at | timestamptz | False | — | False |

### persona

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_identifier | text | False | — | False |
| label | text | False | — | True |
| is_cohort_member | boolean | False | — | False |
| created_at | timestamptz | False | — | False |

### fhir_resource

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| resource_type | text | False | — | False |
| resource_json | jsonb | False | — | False |
| source_origin | text | False | — | False |
| effective_date | timestamptz | False | — | True |
| created_at | timestamptz | False | — | False |

### intake_response

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| question_key | text | False | — | False |
| answer_json | jsonb | False | — | False |
| source_origin | text | False | — | False |
| created_at | timestamptz | False | — | False |

### extracted_signal

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| source_resource_id | uuid | False | fhir_resource.id | False |
| signal_type | text | False | — | False |
| value_json | jsonb | False | — | False |
| source_text_snippet | text | False | — | False |
| created_at | timestamptz | False | — | False |

### score_result

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| tier | text | False | — | False |
| model_score | numeric | False | — | True |
| history_reachable | text | False | — | False |
| one_line_reason | text | False | — | False |
| lowered_by_workup | boolean | False | — | False |
| condition_pack_id | uuid | False | condition_pack.id | False |
| created_at | timestamptz | False | — | False |

### evidence_item

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| score_result_id | uuid | False | score_result.id | False |
| direction | text | False | — | False |
| description | text | False | — | False |
| source_resource_id | uuid | False | fhir_resource.id | True |
| conflicting_label | text | False | — | True |
| is_top_evidence | boolean | False | — | False |

### criteria_result

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| score_result_id | uuid | False | score_result.id | False |
| criterion_name | text | False | — | False |
| met | boolean | False | — | False |
| detail | text | False | — | True |

### suggested_workup

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| score_result_id | uuid | False | score_result.id | False |
| item | text | False | — | False |
| reason | text | False | — | False |

### workup_outcome

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| clinician_id | uuid | False | clinician.id | False |
| result | text | False | — | False |
| details_json | jsonb | False | — | True |
| created_at | timestamptz | False | — | False |

### decision

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| clinician_id | uuid | False | clinician.id | False |
| decision | text | False | — | False |
| reason | text | False | — | False |
| created_at | timestamptz | False | — | False |

### share_link

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| token | text | True | — | False |
| persona_id | uuid | False | persona.id | False |
| created_at | timestamptz | False | — | False |

### condition_pack

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| name | text | False | — | False |
| version | text | False | — | False |
| config_json | jsonb | False | — | False |
| is_active | boolean | False | — | False |

### pipeline_job

| Field | Type | PK | FK | Nullable |
|---|---|---|---|---|
| id | uuid | True | — | False |
| persona_id | uuid | False | persona.id | False |
| status | text | False | — | False |
| current_step | text | False | — | True |
| error | text | False | — | True |
| created_at | timestamptz | False | — | False |
<!-- sdlc:auto:end entities -->

<!-- sdlc:auto:start relationships -->
| Source | Target | Type |
|---|---|---|
| clinician | session | one-to-many |
| persona | fhir_resource | one-to-many |
| persona | intake_response | one-to-many |
| persona | extracted_signal | one-to-many |
| fhir_resource | extracted_signal | one-to-many |
| persona | score_result | one-to-many |
| score_result | evidence_item | one-to-many |
| score_result | criteria_result | one-to-many |
| score_result | suggested_workup | one-to-many |
| fhir_resource | evidence_item | one-to-many |
| condition_pack | score_result | one-to-many |
| persona | workup_outcome | one-to-many |
| persona | decision | one-to-many |
| persona | share_link | one-to-many |
| persona | pipeline_job | one-to-many |
<!-- sdlc:auto:end relationships -->

<!-- sdlc:auto:start er-diagram -->
```mermaid
erDiagram
  clinician {
    uuid id PK
    text email
    text password_hash
    boolean is_active
    timestamptz created_at
  }
  session {
    text token PK
    uuid clinician_id FK
    timestamptz created_at
    timestamptz last_active_at
    timestamptz expires_at
    boolean revoked
  }
  invite_link {
    text token PK
    boolean is_valid
    timestamptz expires_at
    timestamptz created_at
  }
  persona {
    uuid id PK
    text persona_identifier
    text label
    boolean is_cohort_member
    timestamptz created_at
  }
  fhir_resource {
    uuid id PK
    uuid persona_id FK
    text resource_type
    jsonb resource_json
    text source_origin
    timestamptz effective_date
    timestamptz created_at
  }
  intake_response {
    uuid id PK
    uuid persona_id FK
    text question_key
    jsonb answer_json
    text source_origin
    timestamptz created_at
  }
  extracted_signal {
    uuid id PK
    uuid persona_id FK
    uuid source_resource_id FK
    text signal_type
    jsonb value_json
    text source_text_snippet
    timestamptz created_at
  }
  score_result {
    uuid id PK
    uuid persona_id FK
    text tier
    numeric model_score
    text history_reachable
    text one_line_reason
    boolean lowered_by_workup
    uuid condition_pack_id FK
    timestamptz created_at
  }
  evidence_item {
    uuid id PK
    uuid score_result_id FK
    text direction
    text description
    uuid source_resource_id FK
    text conflicting_label
    boolean is_top_evidence
  }
  criteria_result {
    uuid id PK
    uuid score_result_id FK
    text criterion_name
    boolean met
    text detail
  }
  suggested_workup {
    uuid id PK
    uuid score_result_id FK
    text item
    text reason
  }
  workup_outcome {
    uuid id PK
    uuid persona_id FK
    uuid clinician_id FK
    text result
    jsonb details_json
    timestamptz created_at
  }
  decision {
    uuid id PK
    uuid persona_id FK
    uuid clinician_id FK
    text decision
    text reason
    timestamptz created_at
  }
  share_link {
    text token PK
    uuid persona_id FK
    timestamptz created_at
  }
  condition_pack {
    uuid id PK
    text name
    text version
    jsonb config_json
    boolean is_active
  }
  pipeline_job {
    uuid id PK
    uuid persona_id FK
    text status
    text current_step
    text error
    timestamptz created_at
  }
  clinician ||--o{ session : "one-to-many"
  persona ||--o{ fhir_resource : "one-to-many"
  persona ||--o{ intake_response : "one-to-many"
  persona ||--o{ extracted_signal : "one-to-many"
  fhir_resource ||--o{ extracted_signal : "one-to-many"
  persona ||--o{ score_result : "one-to-many"
  score_result ||--o{ evidence_item : "one-to-many"
  score_result ||--o{ criteria_result : "one-to-many"
  score_result ||--o{ suggested_workup : "one-to-many"
  fhir_resource ||--o{ evidence_item : "one-to-many"
  condition_pack ||--o{ score_result : "one-to-many"
  persona ||--o{ workup_outcome : "one-to-many"
  persona ||--o{ decision : "one-to-many"
  persona ||--o{ share_link : "one-to-many"
  persona ||--o{ pipeline_job : "one-to-many"
```
<!-- sdlc:auto:end er-diagram -->
