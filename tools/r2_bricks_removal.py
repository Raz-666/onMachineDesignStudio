"""Conservative straight-down extraction proof for the WHOLE printed support.

After bed release and removal of any connecting brim, translate all support
beads down relative to the part. Every bead footprint must clear every original
printed bead at its own height and below, with an explicit 0.1mm margin. No
point/nozzle flood-fill or fictional exit from a lid-and-floor cavity. This is
nominal geometric evidence, not a physical breakaway/strength certification.
"""
from r2_catalog import CatalogError

REMOVAL_CLEARANCE_MM=.1
MAX_REMOVAL_TESTS=320400


def downward(source_ink,support_ink,tick=lambda:None,source_masks=None):
    from r2_bricks_gcode import JOIN_MM,MAX_LAYERS
    from shapely.prepared import prep
    if len(source_ink)>MAX_LAYERS:raise CatalogError('Bricks: Stuetz-Entnahme-Schichtbudget ueberschritten')
    if source_masks is not None and len(source_masks)!=len(source_ink):
        raise CatalogError('Bricks: unvollstaendige Entnahme-Huellflaechen')
    if len(source_ink)!=len(support_ink):raise CatalogError('Bricks: unvollstaendiger Stuetz-Entnahmenachweis')
    obstacles=[];checked=0;area=0.;tests=0
    for n,(source,support) in enumerate(zip(source_ink,support_ink)):
        tick()
        if source_masks is not None:
            # A simple conservative envelope avoids processing thousands of
            # nearly coincident hatch-bead vertices. It must actually contain
            # EVERY printed source bead, not merely be assumed to contain it.
            envelope=source_masks[n].buffer(JOIN_MM*2)
            if not source.is_empty and not envelope.covers(source):
                raise CatalogError('Bricks: Entnahme-Huellflaeche deckt Quellbahnen nicht')
            source=envelope
        if not source.is_empty:obstacles.append(prep(source.buffer(REMOVAL_CLEARANCE_MM,join_style=1)))
        if support.is_empty:continue
        # Keep the layers separate: repeated unions of nearly coincident
        # source rings can grow a huge GEOS arrangement despite a small model.
        for obstacle in obstacles:
            tests+=1
            if tests>MAX_REMOVAL_TESTS:raise CatalogError('Bricks: Stuetz-Entnahme-Arbeitsbudget ueberschritten')
            if tests%128==0:tick()
            if obstacle.intersects(support):
                raise CatalogError('Bricks: eingeschlossene Modellstuetze ohne seitlichen Zugang oder freien Gesamt-Abzugsweg nach unten')
        checked+=1;area+=support.area
    if not checked:raise CatalogError('Bricks: Stuetz-Entnahmenachweis ohne reale Extrusion')
    return dict(direction='DOWN',whole_support_checked=True,clearance_mm=REMOVAL_CLEARANCE_MM,
                after_bed_release=True,requires_brim_release=True,printed_layers_checked=checked,summed_bead_area_mm2=area,
                source_layer_tests=tests,physical_removal_verified=False)
