"""Height-profile interpolation for Scale XY.

Points carry z as a percentage of object height, x/y as scale factors and
curve for the incoming segment. At most four optional control points are
accepted. Linear interpolation and zero-slope cubic Bezier smoothstep are
monotonic between each pair, so extrema occur at control points.
"""
import math


def normalize_points(points):
    if not isinstance(points,(list,tuple)) or len(points)>4:
        raise ValueError('scale profile permits at most four intermediate points')
    out=[]
    for p in points:
        if not isinstance(p,dict):raise ValueError('invalid scale point')
        try:
            pos=float(p['pos']);x=float(p['x']);y=float(p['y'])
            curve=str(p.get('curve','bezier')).lower()
        except (TypeError,ValueError,KeyError):raise ValueError('invalid scale point')
        if (not all(math.isfinite(v) for v in (pos,x,y)) or not 0<pos<100 or
                not .25<=x<=3 or not .25<=y<=3 or curve not in ('linear','bezier')):
            raise ValueError('scale point needs height 1..99%, X/Y 25..300% and a curve')
        out.append({'pos':pos,'x':x,'y':y,'curve':curve})
    out.sort(key=lambda p:p['pos'])
    if any(a['pos']==b['pos'] for a,b in zip(out,out[1:])):
        raise ValueError('scale points need different heights')
    return out


def evaluate(points, bottom, top, position, top_curve='linear'):
    """Return (x,y) for a normalized 0..1 height.

    Each point selects the interpolation arriving at it; top_curve selects
    the last segment. Clamping applies only outside the object's height.
    """
    if top_curve not in ('linear','bezier'):raise ValueError('invalid final curve')
    t=max(0.,min(1.,float(position)))
    knots=[(0.,float(bottom[0]),float(bottom[1]),'linear')]
    knots.extend((p['pos']/100.,p['x'],p['y'],p['curve']) for p in points)
    knots.append((1.,float(top[0]),float(top[1]),top_curve))
    for left,right in zip(knots,knots[1:]):
        if t<=right[0]:
            f=(t-left[0])/(right[0]-left[0])
            if right[3]=='bezier':f=f*f*(3.-2.*f)
            return (left[1]+(right[1]-left[1])*f,left[2]+(right[2]-left[2])*f)
    return tuple(top)
