"""Original-fidelity requirements for Botanicals, not a substitute CAD generator.

The uploaded catalogue is an unverified/adapted BOM draft. It does not identify
an official set or define part topology, attachment transforms or fin supports.
Never promote envelopes, generic R2 flower meshes or part names to originals.
"""
from collections import Counter
import hashlib
from pathlib import Path

from botanicals_modul import _erstelle_standard_katalog, HALTUNG_MODIFIKATOREN

SOURCE = Path(__file__).resolve().parents[1] / 'docs-notes/imported-26.34/botanicals_modul.original.py.txt'
REQUIRED_INPUTS = (
    ('original_identity', 'Exact original set/model ID, revision and reference source'),
    ('authoritative_inventory', 'Original per-variant part IDs, colors and counts (catalogue is a draft)'),
    ('part_geometry', 'Reference geometry/dimensions for each original part, including undersides, clips and ball sockets'),
    ('assembly', 'Original assembly steps and connection positions/orientations; same assembled result'),
    ('print_strategy', 'Part-specific printable orientation, generated fin supports/contact gaps and brim strategy'),
)


def reference_audit(plant, posture='gerade', quantity=1):
    if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= 12:
        raise ValueError('Quantity must be an integer in 1..12')
    catalogue = _erstelle_standard_katalog()
    if plant not in catalogue or posture not in HALTUNG_MODIFIKATOREN:
        raise ValueError('Unknown plant or posture')
    variant = catalogue[plant]
    # Separate color as well as part ID; identical IDs must not drop quantities.
    groups = [('stem', variant.stiel_teile), ('posture_joint', HALTUNG_MODIFIKATOREN[posture]),
              ('head', variant.bauteile_basis)]
    totals = Counter()
    details = {}
    steps = []
    for role, entries in groups:
        lines = []
        for part, count in entries:
            key = (part.teil_nr, part.farbe)
            totals[key] += count * quantity
            row = details.setdefault(key, dict(part_id=part.teil_nr, color=part.farbe,
                                               catalogue_names=set(), roles=set(),
                                               fin_supports_requested=False))
            row['catalogue_names'].add(part.name)
            row['roles'].add(role)
            row['fin_supports_requested'] |= part.braucht_fin_supports
            lines.append(dict(part_id=part.teil_nr, color=part.farbe, count=count * quantity))
        if lines:
            steps.append(dict(role=role, parts=lines, geometrically_verified=False))
    parts = []
    for key in sorted(totals):
        row = dict(details[key])
        row['catalogue_names'] = sorted(row['catalogue_names'])
        row['roles'] = sorted(row['roles'])
        row.update(count=totals[key], reference_mesh=None, original_geometry_verified=False)
        parts.append(row)
    return dict(schema='r2-botanicals-reference/1', plant=plant, posture=posture, quantity=quantity,
                status='BLOCKED_REFERENCE', original_fidelity_required=True,
                original_identity=None, original_inventory_verified=False,
                same_assembled_result_verified=False, print_ready=False,
                automatic_substitutions=False, native_adaptation_accepted_as_replica=False,
                source=dict(file='docs-notes/imported-26.34/botanicals_modul.original.py.txt',
                            sha256=hashlib.sha256((SOURCE if SOURCE.is_file() else Path(__file__).with_name('botanicals_modul.py')).read_bytes()).hexdigest(),
                            scope='uploaded catalogue draft, NOT an official original-set inventory',
                            catalogue_calls_plant_adapted='adaptiert' in variant.name),
                catalogue_bom=parts, catalogue_part_count=sum(totals.values()),
                catalogue_role_groups=steps,
                assembly_warning='Role groups account for parts only. No connection transforms or original assembly proof.',
                missing_inputs=[dict(id=key, requirement=text, status='MISSING') for key, text in REQUIRED_INPUTS],
                physical_acceptance_required=['clutch/clip elasticity', 'ball-joint hold and motion',
                                              'fin-support removal', 'assembled fit/stability'])


def catalogue_audit():
    """All 75 catalogue variants; no generated/adapted meshes count as evidence."""
    variants = [reference_audit(plant, posture) for plant in _erstelle_standard_katalog()
                for posture in HALTUNG_MODIFIKATOREN]
    return dict(schema='r2-botanicals-catalogue-audit/1',
                plants=len(_erstelle_standard_katalog()), variants=len(variants),
                distinct_part_ids=sorted({p['part_id'] for v in variants for p in v['catalogue_bom']}),
                original_ready_variants=0, records=variants)
