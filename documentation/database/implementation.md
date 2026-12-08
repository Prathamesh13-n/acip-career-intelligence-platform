# Implemented ACIP schema

The [full design DBML](acip.dbml) models the original project specification. The working implementation uses typed tables for the user-owned workflows and JSON for bounded collections that are loaded and updated with their parent, such as interview turns and roadmap items.

```mermaid
erDiagram
    USER ||--o{ RESUME : owns
    USER ||--o{ RESUME_ANALYSIS : runs
    RESUME o|--o{ RESUME_ANALYSIS : supports
    USER ||--o{ ASSESSMENT_ATTEMPT : submits
    USER ||--o{ INTERVIEW : practices
    USER ||--o{ PROJECT : documents
    USER ||--o{ ROADMAP : follows
    USER ||--o{ JOB_APPLICATION : tracks
    USER ||--o{ PREPARATION_PLAN : completes
    USER ||--o| GIT_HUB_IDENTITY : connects
    USER ||--o{ STORED_FILE : owns
    PROJECT }o--o| STORED_FILE : references
```

Candidate resources use UUIDs and have owner indexes. Attempt history preserves prior assessments. Files are stored outside the database under opaque object keys. Content digests prevent duplicate files for the same user and purpose. Account deletion removes owned storage objects and database rows.

## Upgrade path

On startup, the versioned bootstrap creates domain tables if absent. Migration 1 copies existing generic records into the new tables while preserving IDs, owners and timestamps. The transaction records its applied version so it can run safely again. Old rows are kept during the upgrade and are removed when the corresponding account is deleted. Stop the app and make a database backup before applying schema changes to any shared deployment.

## Queries and derived views

The API derives the Digital Twin from resume claims and timestamped assessment evidence. Career recommendations read the target role and demonstrated skills. The public feed uses a one-hour cache and saved listing references are retained with applications. The tracker uses a uniqueness constraint to prevent multiple copies of the same listing for a candidate.
