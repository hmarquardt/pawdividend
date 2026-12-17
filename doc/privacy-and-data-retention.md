# Sandbox privacy and retention

PawDividend is for fictional inputs and records. Do not submit real participant identifiers, animal records, contact details or financial information. API field restrictions and pattern matches reject common tax, national ID and card-like inputs. They cannot determine whether ordinary free text describes a real person.

The workspace session cookie gates access to all private endpoints. Fictional role selection operates within that workspace. Rescuers need an assigned organization to make submissions, and operator access is confined to the same workspace. Profile contact references use process-local Fernet encryption unless a development key is explicitly configured. Workspace API data bypasses the service worker cache.

The default workspace expires after one hour. Expiry, reset and normal application shutdown remove the active local workspace files. A process crash can leave disposable files in operating-system temporary storage. The prototype has no backup retention program, storage recovery guarantees or production deletion SLA. The historical organization retention-days field is a fixture policy input.

Profile export includes the fictional actor's profile, authored animal and need records, contributions and receipts. Profile erasure clears the encrypted contact and removes the display identity from the actor profile. It retains linkable accounting records, prior receipts and submission text until workspace cleanup. The API audit log describes synthetic actions within the workspace. Reset clears it together with the rest of the workspace.

A separately authorized live system would require a charity-owned privacy program, key management, data access governance, incident handling and verified finance retention and deletion schedules. [Live operation approval checklist](live-operation-approval-checklist.md)

## Phase 2C additions

**Analytics is inert by default.** The first-party `static/analytics.js` client posts to the portfolio CFLab collector only when the owner sets `PAWDIVIDEND_ANALYTICS_SITE_ID` on an approved public host. It sets no cookies and no `localStorage` entries, uses a 30-minute `sessionStorage` session id that rotates on inactivity, honours Do Not Track and Global Privacy Control, ignores unknown/preview/local hosts, never runs on the 404 page, and sends only the five UTM parameters plus pathname and title. No form value, no query string and no identifier is transmitted.

**Scope of privacy export.** `/api/privacy/export` returns the requested persona's profile, authored animals and needs, contributions and receipts. Because the sandbox shares one workspace across its fictional personas, any holder of the workspace capability can request any seeded persona's export. This is a deliberate demonstration simplification and must not be described as per-person access control; a real deployment would bind export to an authenticated subject.
