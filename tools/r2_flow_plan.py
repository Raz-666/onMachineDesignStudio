"""FLOW calibration geometry pilot, not an executable print job (26.41).

Pure, bounded planner; .42 queue adapter publishes preflight bundles only.
No printer/network/filesystem access here and no auto-start.
The active FLOW_TEST entry is intentionally unchanged until queue/start/cleanup
and real Virtual-SD control contracts are integrated. serialize_preview emits
comments only: a .gcode rename cannot accidentally run an incomplete job.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math


SCHEMA = 'r2-flow-plan/1'
LEGACY_FILAMENT_AREA = 2.405  # Preserve the existing FLOW_TEST measurement oracle.


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False)


def number(value, name, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + ': finite numeric value required')
    value = float(value)
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(name + ': out of range')
    return value


@dataclass(frozen=True)
class Machine:
    """Explicit hardware snapshot; no guessed bed/heater limits."""
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    z_max: float
    nozzle: float
    filament: float
    max_velocity: float
    max_accel: float
    hotend_max: float
    bed_max: float

    def __post_init__(self):
        for key, value in asdict(self).items():
            number(value, key, -10000, 10000)
        if not (self.x_min < self.x_max and self.y_min < self.y_max
                and self.z_max > 0 and 0.2 <= self.nozzle <= 1.2
                and abs(self.filament - 1.75) < 0.000001
                and self.max_velocity > 0 and self.max_accel > 0
                and self.hotend_max > 175 and self.bed_max > 5):
            raise ValueError('Invalid machine snapshot (legacy flow requires 1.75mm filament)')


# Existing FLOW_TEST defaults, intentionally NOT a new material inheritance policy.
# A future queue adapter must freeze the chosen material/hardware values here.
DEFAULTS = dict(size=30., height=10., layer=0.2, flow=100., speed=60.,
                hotend=210., bed=60., accel=3000., center_x=110., center_y=110.)
SAVED_KEYS = dict(size='flow_t_size', height='flow_t_height', layer='flow_t_layer',
                  flow='flow_t_flow', speed='flow_t_speed', hotend='flow_t_hotend',
                  bed='flow_t_bed', accel='pa_cal_accel')


@dataclass(frozen=True)
class FlowSpec:
    machine: Machine
    size: float
    height: float
    layer: float
    flow: float
    speed: float
    hotend: float
    bed: float
    accel: float
    center_x: float
    center_y: float
    width: float
    # JSON, rather than a mutable nested dict in a frozen dataclass.
    provenance_json: str

    def __post_init__(self):
        if not isinstance(self.machine, Machine):
            raise ValueError('Explicit Machine required')
        m = self.machine
        limits = dict(size=(10,120), height=(0.500001,m.z_max), layer=(0.050001,0.75),
                      flow=(50,300), speed=(1,m.max_velocity), hotend=(170,m.hotend_max-5),
                      bed=(0,m.bed_max-5), accel=(1,m.max_accel),
                      center_x=(m.x_min,m.x_max), center_y=(m.y_min,m.y_max),
                      width=(max(0.200001,m.nozzle),m.nozzle*2))
        for key, (low, high) in limits.items():
            number(getattr(self,key), key, low, high)
        if not 1 <= self.layers <= 400:
            raise ValueError('HEIGHT/LAYER must give 1..400 layers')
        provenance = json.loads(self.provenance_json)
        keys = set(limits)
        if not isinstance(provenance, dict) or set(provenance) != keys:
            raise ValueError('Provenance must cover every tool parameter')
        if any(v not in ('explicit','saved','legacy-default','hardware')
               for v in provenance.values()):
            raise ValueError('Unknown parameter source')
        # Brim's outer bead edge plus 2mm travel clearance must fit, not just
        # the model centerline. No clamping: that would silently distort a test.
        x0,y0,x1,y1 = self.envelope
        if not (m.x_min+2 <= x0 < x1 <= m.x_max-2
                and m.y_min+2 <= y0 < y1 <= m.y_max-2):
            raise ValueError('Object plus touching 2mm brim and clearance exceeds bed')
        # Legacy E rounds twice. Reject degenerate rounded extrusion rather
        # than emitting zero-volume measurement segments on extreme inputs.
        if self.e_per_mm <= 0 or round(self.size*self.e_per_mm,3) <= 0:
            raise ValueError('Extrusion vanished after legacy rounding')

    @property
    def layers(self):
        return int(self.height / self.layer)

    @property
    def actual_height(self):
        return round(self.layers * self.layer,2)

    @property
    def e_per_mm(self):
        return round(self.width*self.layer/LEGACY_FILAMENT_AREA*self.flow/100.,4)

    @property
    def envelope(self):
        x0,x1,y0,y1 = bounds(self,0)
        edge = 2.0 + self.width/2
        return (x0-edge,y0-edge,x1+edge,y1+edge)


def freeze(machine, explicit=None, saved=None):
    """Resolve once, validate, detach from mutable printer state.

    Canonical tool names only. Unknown explicit fields fail closed. Unlike old
    macros, invalid values aren't silently reset to defaults or persisted.
    """
    explicit = dict(explicit or {})
    saved = dict(saved or {})
    if set(explicit) - (set(DEFAULTS) | {'width'}):
        raise ValueError('Unknown FLOW parameter')
    values, sources = {}, {}
    for key, default in dict(DEFAULTS, width=round(machine.nozzle*1.15,3)).items():
        if key in explicit:
            values[key], sources[key] = explicit[key], 'explicit'
        elif key in SAVED_KEYS and SAVED_KEYS[key] in saved:
            values[key], sources[key] = saved[SAVED_KEYS[key]], 'saved'
        else:
            values[key] = default
            sources[key] = 'hardware' if key == 'width' else 'legacy-default'
    return FlowSpec(machine=machine, provenance_json=canonical(sources), **values)


@dataclass(frozen=True)
class Segment:
    layer: int
    kind: str
    x: float
    y: float
    z: float
    e: float
    feed: float


def bounds(spec, offset):
    return (round(spec.center_x-spec.size/2,2)-offset,
            round(spec.center_x+spec.size/2,2)+offset,
            round(spec.center_y-spec.size/2,2)-offset,
            round(spec.center_y+spec.size/2,2)+offset)


def plan(spec):
    """One hollow four-side contour per layer + contacting concentric L1 brim.

    Extrusion remains relative. Brim travels use no extrusion; extrusion rings
    use the same bead width as the wall. First-layer wall AND brim feed <=50%.
    No heater/home/mesh/start/end commands are smuggled into this geometry API.
    """
    if not isinstance(spec, FlowSpec):
        raise ValueError('Validated FlowSpec required')
    result = []
    # Offsets exactly span 2mm, pitch <= width: every bead touches/overlaps the
    # next; innermost brim touches the model's actual wall bead. Outer first.
    rings = math.ceil(2.0/spec.width)
    for index in range(rings,0,-1):
        offset = 2.0*index/rings
        x0,x1,y0,y1 = bounds(spec,offset)
        z = round(spec.layer,2)
        feed = spec.speed*30
        result.append(Segment(1,'brim-travel',x0,y0,z,0,6000))
        edge_e = round((spec.size+2*offset)*spec.e_per_mm,3)
        for x,y in ((x1,y0),(x1,y1),(x0,y1),(x0,y0)):
            result.append(Segment(1,'brim',x,y,z,edge_e,feed))
    x0,x1,y0,y1 = bounds(spec,0)
    result.append(Segment(1,'wall-travel',x0,y0,round(spec.layer,2),0,6000))
    for layer in range(1,spec.layers+1):
        z = round(layer*spec.layer,2)
        feed = spec.speed*(30 if layer == 1 else 60)
        for x,y in ((x1,y0),(x1,y1),(x0,y1),(x0,y0)):
            result.append(Segment(layer,'wall',x,y,z,round(spec.size*spec.e_per_mm,3),feed))
    return tuple(result)


def manifest(spec):
    """Content-addressed geometry evidence, NEVER a ready-to-print receipt."""
    segments = [asdict(s) for s in plan(spec)]
    parameters = asdict(spec)
    parameters['provenance'] = json.loads(parameters.pop('provenance_json'))
    content = dict(schema=SCHEMA, status='BLOCKED_INTEGRATION', tool='Flow',
                   parameters=parameters, actual_height=spec.actual_height,
                   layers=spec.layers, brim_mm=2, first_layer_speed_factor=0.5,
                   envelope=list(spec.envelope), geometry=segments,
                   limitations=['Queue preflight alone does not establish a controllable print job',
                                'No executable SD file or safe start/end contract',
                                'No material inheritance/result validity policy',
                                'No integrated pause/Z/fan/cancel proof',
                                'No hardware adhesion or dimensional validation'])
    return dict(content, sha256=hashlib.sha256(canonical(content).encode()).hexdigest())


def serialize_preview(spec):
    """Comments only, including coordinates: intentionally NOT printable G-code."""
    receipt = manifest(spec)
    lines = ['; R2 FLOW geometry preview ONLY - NOT A PRINT JOB',
             '; BLOCKED_INTEGRATION '+receipt['sha256']]
    lines.extend('; '+canonical(item) for item in receipt['geometry'])
    return '\n'.join(lines)+'\n'
