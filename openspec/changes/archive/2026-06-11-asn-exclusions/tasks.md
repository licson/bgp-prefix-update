## 1. Database: ASN Exclusions Table

- [x] 1.1 Add `asn_exclusions` SQLAlchemy model to `db/tables.py`
- [x] 1.2 Generate and run Alembic migration for the new table
- [x] 1.3 Add `asn_exclusions` table creation to the database initialization SQL

## 2. Backend: ASN Exclusion API

- [x] 2.1 Create `GET /api/exclusions/asns` endpoint returning all ASN exclusions
- [x] 2.2 Create `POST /api/exclusions/asns` endpoint accepting `{asn: number}`
- [x] 2.3 Create `DELETE /api/exclusions/asns/{asn}` endpoint
- [x] 2.4 Add audit logging for all ASN exclusion mutations
- [x] 2.5 Add input validation (ASN must be a valid 32-bit ASN number)

## 3. Backend: ASN Exclusion in Merge/Filter Step

- [x] 3.1 Load ASN exclusion list at the start of the prefix merge/filter step into an in-memory set
- [x] 3.2 Add check in the filter step: drop prefix if its origin ASN is in the exclusion set
- [x] 3.3 Record drop reason as "asn excluded" in prefix history

## 4. Frontend: ASN Exclusion UI

- [x] 4.1 Add "ASN Exclusions" tab to the Exclusions page alongside the existing Prefix tab
- [x] 4.2 Implement ASN exclusion list table showing ASN, added_by, added_at
- [x] 4.3 Add input field for adding an ASN exclusion (validated ASN number input)
- [x] 4.4 Add delete button for each ASN exclusion row
- [x] 4.5 Wire up to the ASN exclusion API endpoints with TanStack Query mutations

## 5. Verification

- [ ] 5.1 Verify ASN exclusions are stored and returned correctly
- [ ] 5.2 Verify excluded ASN's prefixes are dropped in the next fetch cycle
- [ ] 5.3 Verify removing an ASN exclusion restores its prefixes in the next fetch cycle
- [ ] 5.4 Verify the UI tabs work correctly and data refreshes after add/remove