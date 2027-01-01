---
name: database-design
description: >-
  Use when designing or changing database schemas, data models, ORM mappings,
  indexes, or migrations, or when reviewing and diagnosing ER diagrams before
  implementation.
---

# Database Design, ORM Review & Visual ERD Diagnosis

## 1. Pre-Implementation Spec Gate
Before writing migrations or persistence code, produce and review a database design spec covering six areas:

1. **Entities & Lifecycle**
   - Define each core entity's single responsibility, ownership, and tenant boundary (if multi-tenant).
   - Decide mutable vs. append-only records and hard-delete vs. soft-delete semantics up front.
2. **Database-Enforced Integrity**
   - Enforce constraints in the database, not only in application/ORM validators:
     - Primary keys (e.g., UUIDv7 or `bigint` identity; avoid exposing raw sequential IDs externally when sensitive).
     - Foreign keys with explicit `ON DELETE` / `ON UPDATE` rules (`RESTRICT`, `CASCADE`, `SET NULL`).
     - `NOT NULL`, `UNIQUE` (including composite and partial unique indexes), and `CHECK` constraints for ranges/states.
3. **Normalization & Deliberate Denormalization**
   - Default to **3NF**: one source of truth per fact; no multi-value CSV columns or repeated numbered columns (`tag1`, `tag2`).
   - Denormalize only for a measured read bottleneck, and document the sync mechanism (same transaction, trigger, or async rebuild).
   - Snapshot mutable reference values in historical records (e.g., store `unit_price_cents` on `order_items` rather than joining live product prices).
4. **Access Patterns & Index Plan**
   - List the primary read/write queries first (filters, joins, sorts, pagination).
   - Index foreign keys and create composite indexes in **equality-then-range** column order; use partial/covering indexes where selective.
   - Avoid indexing every column; use keyset/cursor pagination instead of deep `OFFSET` on large tables.
5. **ORM Mapping Review**
   - Confirm ORM types, lengths, nullability, defaults, and unique/FK constraints match the DB schema 1:1.
   - Audit for N+1 queries (define eager-loading strategy per hot path), transaction boundaries, and concurrency control (optimistic `version` column or `SELECT FOR UPDATE`).
   - Disable ORM auto-sync / destructive schema push in production; use explicit versioned migrations only.
6. **Migration Safety (Expand-and-Contract)**
   - Keep migrations backward-compatible with running containers for zero-downtime deploys:
     1. *Expand*: add new nullable column/table.
     2. *Backfill*: populate in bounded batches.
     3. *Switch*: deploy app code reading/writing the new structure.
     4. *Contract*: add `NOT NULL` / drop old column in a later release.
   - Build indexes without blocking writes where supported (e.g., PostgreSQL `CREATE INDEX CONCURRENTLY`), document rollback behavior, and test migrations on realistic data volume.

## 2. Good ER Model Standards
- **Single concept per table**: split god-tables; avoid generic polymorphic (`entity_type` + `entity_id`) joins unless justified, because they defeat DB foreign-key integrity.
- **Explicit cardinality & join tables**: specify `1:1`, `1:N`, or `M:N` on every edge; resolve `M:N` with a named join table that can carry attributes (`role`, `created_at`).
- **Accurate types**: exact `NUMERIC`/`DECIMAL` or integer minor units for money (never `FLOAT`), UTC timestamps (`timestamptz`), consistent naming convention.
- **Acyclic mandatory FKs**: eliminate circular mandatory foreign keys that cause insert/delete deadlocks.

## 3. Visualized ERD & ORM Diagnosis Workflow
Visualize both the **intended design** and the **implemented ORM/DB schema** to surface structural flaws that text hides.

### Step A: Design-Time ERD (Spec Phase)
Include a Mermaid `erDiagram` in the spec or design artifact (version-controlled, diffable in PRs, rendered natively):

```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : referenced_by

    USERS {
        uuid id PK
        text email UK
        timestamptz created_at
    }
    ORDERS {
        uuid id PK
        uuid user_id FK
        text status
        timestamptz created_at
    }
    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        uuid product_id FK
        int quantity
        int unit_price_cents
    }
```

Use DBML (`dbdiagram.io`) as an optional supplement when interactive team exploration is needed.

### Step B: Reverse-Generated ORM / DB ERD (Verification & Diagnosis)
After generating migrations/ORM models, render the actual schema visually and diff it against the design ERD:
- **Database-level (stack-agnostic)**: `tbls` (generates Markdown + Mermaid/SVG ERDs and lints missing FKs/indexes in CI), `SchemaSpy`, `eralchemy2`.
- **ORM-level**: `rails-erd` (Rails), `django-extensions` `graph_models` (Django), `sqlalchemy_schemadisplay` (SQLAlchemy), `prisma-erd-generator` (Prisma).

### Step C: Visual Diagnostic Checklist
Inspect the diagram for these defects before approval:
- [ ] **Orphan tables**: tables with zero edges (missing FK or dead schema).
- [ ] **Hub / god-tables**: tables accumulating excessive incoming/outgoing edges (split by bounded context).
- [ ] **FK cycles**: circular dependency paths that break ordered inserts, cascades, or rollbacks.
- [ ] **Suspicious `1:1` or missing join tables**: unnecessary splits, or `M:N` relations missing metadata/uniqueness.
- [ ] **Spec vs. ORM drift**: missing FKs, wrong cardinality, nullable/type mismatches, or unindexed foreign keys between the spec ERD and reverse-generated ORM ERD.

## 4. Sign-Off Gate Before Implementation
- [ ] Spec includes Mermaid `erDiagram` and query/index plan.
- [ ] Visual diagnostic checklist has zero unresolved defects.
- [ ] ORM mappings match DB constraints and migrations follow expand-and-contract safety.
