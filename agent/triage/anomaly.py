from statistics import median
from math import isfinite
from datetime import datetime

def anomalies(points, z_threshold, min_points, history=5):
    """Ordered, finite observations; same-direction persistent deviation with cadence check."""
    seconds = lambda t: datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
    points = sorted((p for p in points if isinstance(p[1], (int,float)) and not isinstance(p[1],bool) and isfinite(p[1])),key=lambda p:seconds(p[0]))
    baseline, run, direction = [], [], 0
    for ts, value, ref in points:
        if len(baseline) >= history:
            vals = [v for _,v,_ in baseline[-60:]]
            med = median(vals); mad = median(abs(v-med) for v in vals)
            scale = max(1.4826*mad, 0.05*abs(med), 0.01)
            z=(value-med)/scale
            if abs(z)>=z_threshold:
                sign=1 if z>0 else -1
                gaps=[seconds(b[0])-seconds(a[0]) for a,b in zip(baseline,baseline[1:]) if seconds(b[0])>seconds(a[0])]
                # Sparse incident exports can have a long gap from baseline to incident; enforce within run only.
                if run and (sign!=direction or seconds(ts)<=seconds(run[-1][0]) or (gaps and seconds(ts)-seconds(run[-1][0])>3*median(gaps))):
                    if len(run)>=min_points: return run
                    run=[]
                direction=sign; run.append((ts,value,ref)); continue
            if len(run)>=min_points: return run
            run=[]
        baseline.append((ts,value,ref))
    return run if len(run)>=min_points else []
