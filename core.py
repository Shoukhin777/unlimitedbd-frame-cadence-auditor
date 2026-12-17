"""Pure, offline audit logic. No external service calls."""
from datetime import datetime, timezone
import math,statistics

def integer(v, low=0, high=10**12):
    if type(v) is not int or not low<=v<=high: raise ValueError("invalid integer")
    return v

def number(v, low, high):
    if type(v) not in (int,float) or not low<=v<=high or not math.isfinite(v): raise ValueError("invalid number")
    return v

def sequence(v, limit=10000):
    if not isinstance(v,list) or len(v)>limit: raise ValueError("invalid list")
    return v

def label(v):
    if not isinstance(v,str) or not v.strip() or len(v)>256: raise ValueError("invalid identifier")
    return v

def digest(v):
    if not isinstance(v,str) or len(v)!=64 or any(c not in "0123456789abcdef" for c in v): raise ValueError("invalid SHA256")
    return v

def instant(v):
    if not isinstance(v,str): raise ValueError("invalid timestamp")
    t=datetime.fromisoformat(v.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("timezone required")
    return t.astimezone(timezone.utc)


def frame_rows(rows, size=None, limit=1800):
    rows=sequence(rows,limit)
    if not rows: raise ValueError("empty frames")
    if not isinstance(rows[0],list): raise ValueError("invalid frame")
    n=len(rows[0]) if size is None else size
    if not 1<=n<=65536: raise ValueError("invalid frame size")
    if n*len(rows)>2000000: raise ValueError("too many pixels")
    for f in rows:
        if not isinstance(f,list) or len(f)!=n or any(type(x) is not int or not 0<=x<=255 for x in f):
            raise ValueError("invalid pixels")
    return rows

def pcm(s):
    if not isinstance(s,list) or not 1<=len(s)<=1440000 or any(type(x) is not int or not -32768<=x<=32767 for x in s):
        raise ValueError("invalid PCM")
    return s
def audit(d):
    ts=[integer(t,0,10**12) for t in sequence(d["timestamps_us"],2000)]
    if len(ts)<3: raise ValueError("at least three timestamps")
    fps=number(d["target_fps"],1,240); tol=number(d.get("tolerance_fraction",0.15),0.01,0.9)
    expected=1000000/fps; diffs=[b-a for a,b in zip(ts,ts[1:])]
    flags=[i+1 for i,x in enumerate(diffs) if abs(x-expected)>expected*tol]
    return {"needs_review":bool(flags),"candidate_frames":flags,"nonpositive_intervals":sum(x<=0 for x in diffs),
            "median_interval_us":statistics.median(diffs)}

from media_io import decode_frames,decode_audio,probe,ffjson,local_file

def from_media(path,reference=None):
    from fractions import Fraction
    p=local_file(path)
    stream=next(s for s in probe(p)["streams"] if s.get("codec_type")=="video")
    fps=float(Fraction(stream["avg_frame_rate"]))
    if not 1<=fps<=240: raise ValueError("invalid rate")
    obj=ffjson(["-select_streams","v:0","-read_intervals","%+30","-show_frames","-show_entries","frame=best_effort_timestamp_time"],p)
    raw=[round(float(f["best_effort_timestamp_time"])*1000000) for f in obj["frames"][:1800]]
    origin=raw[0]
    return {"timestamps_us":[t-origin for t in raw],"target_fps":fps}
