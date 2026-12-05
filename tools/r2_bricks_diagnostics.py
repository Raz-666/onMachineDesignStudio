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


class SourceTraceError(CatalogError):
    """Explain a rejected source trace without buffering/clipping that trace.

    Sample only existing GEOS line components, at most 64 predicates and eight
    four-point samples. A sample is NOT claimed to be entirely outside: it is
    an existing source component which failed WHOLE-component containment.
    Diagnostics neither change geometry nor authorize its publication.
    """
    def __init__(self, message, *, stage, z_mm, phase, trace, material):
        super().__init__(message)
        pieces = trace.geoms if hasattr(trace, 'geoms') else (trace,)
        samples = []; examined = 0
        for piece in pieces:
            if examined >= 64 or len(samples) >= MAX_COMPONENTS:
                break
            examined += 1
            if material.covers(piece):
                continue
            if piece.geom_type not in ('LineString', 'LinearRing'):
                continue
            from itertools import islice
            points = [list(p[:2]) for p in islice(piece.coords,4)]
            samples.append(dict(length_mm=float(piece.length),
                                bounds_xy_mm=list(piece.bounds),
                                source_points_xy_mm=points,
                                points_truncated=len(piece.coords)>4,
                                whole_trace_containment=False))
        evidence = dict(stage=stage, coordinate_frame='oriented_source_mm',
                        z_mm=float(z_mm), phase=phase,
                        source_trace_length_mm=float(trace.length),
                        source_trace_components=len(pieces),
                        material_area_mm2=float(material.area),
                        trace_components_examined=examined,
                        trace_scan_truncated=examined<len(pieces),
                        trace_samples=samples, source_geometry_modified=False,
                        numeric_tolerance_expanded=False)
        values = [evidence['z_mm'], evidence['source_trace_length_mm'], evidence['material_area_mm2']]
        for sample in samples:
            values += [sample['length_mm']] + sample['bounds_xy_mm']
            values += [v for p in sample['source_points_xy_mm'] for v in p]
        if all(math.isfinite(v) for v in values):
            self.bricks_geometry_evidence = evidence
