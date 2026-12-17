"""Current beneficiary routing for simulated financial obligations."""

from __future__ import annotations

import sqlite3

NEED_ROUTES = """
SELECT fn.*, o.legal_name AS org_name, o.jurisdiction AS org_jurisdiction,
       o.verification_status AS org_verification_status,
       COALESCE(a.state_region, o.state_region) AS state_region,
       a.fictional_name AS animal_name,
       a.image_filename AS animal_image_filename,
       a.species AS animal_species,
       CASE
           WHEN o.verification_status != 'verified' OR o.currency != fn.currency THEN NULL
           WHEN a.id IS NOT NULL AND a.organization_id != o.id THEN NULL
           WHEN fn.need_scope = 'animal_specific' AND a.id IS NULL THEN NULL
           WHEN o.entity_type = 'registered_charity' THEN o.id
           WHEN p.entity_type = 'registered_charity' AND p.verification_status = 'verified'
                AND p.currency = o.currency AND p.jurisdiction = o.jurisdiction THEN p.id
           ELSE NULL
       END AS route_id
FROM funding_needs fn
JOIN organizations o ON o.id = fn.organization_id
LEFT JOIN organizations p ON p.id = o.administering_charity_id
LEFT JOIN animals a ON a.id = fn.animal_id
"""


def need_route(cur: sqlite3.Cursor, need_id: str) -> sqlite3.Row | None:
    return cur.execute(NEED_ROUTES + " WHERE fn.id = ?", (need_id,)).fetchone()
