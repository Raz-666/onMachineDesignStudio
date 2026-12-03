"""Bounded geometric evidence for rejected original-source candidates.

Only planner-owned labels and finite numeric summaries, never mesh dumps or
remote exception text. Evidence explains rejection; it cannot relax a guard.
"""
import math
from r2_catalog import CatalogError

MAX_COMPONENTS = 8


class GeometryError(CatalogError):
    def __init__(self, message, *, stage, z_mm, geometry, line_width_mm=None):
        super().__init__(message)
        from r2_bricks_gcode import polygons
        pieces = polygons(geometry)
        # Stable bounded prefix; no second unbounded copy/sort of the mesh.
        samples = []
        for piece in pieces[:MAX_COMPONENTS]:
            samples.append(dict(area_mm2=float(piece.area), bounds_xy_mm=list(piece.bounds)))
        evidence = dict(stage=stage, coordinate_frame='oriented_source_mm', z_mm=float(z_mm), area_mm2=float(geometry.area),
                        component_count=len(pieces), components=samples,
                        components_truncated=len(pieces)>MAX_COMPONENTS)
        if line_width_mm is not None:
            evidence['line_width_mm'] = float(line_width_mm)
        values = [evidence['z_mm'], evidence['area_mm2']]
        if line_width_mm is not None:
            values.append(evidence['line_width_mm'])
        for sample in samples:
            values.extend([sample['area_mm2']]+sample['bounds_xy_mm'])
        # Do not serialize non-finite GEOS output as apparently valid evidence.
        if all(math.isfinite(v) for v in values):
            self.bricks_geometry_evidence = evidence
