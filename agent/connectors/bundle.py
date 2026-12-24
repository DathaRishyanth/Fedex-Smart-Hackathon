import json, math, stat
from pathlib import Path
from datetime import datetime
from agent.connectors.base import Connector, Record, Refused
from agent.package.validate import validate

def timestamp(s):
    if not isinstance(s,str) or not s.endswith('Z'): raise ValueError('expected UTC timestamp ending in Z')
    return datetime.fromisoformat(s.replace('Z','+00:00'))

class BundleConnector(Connector):
    MAX_BYTES=32_000_000
    MAX_ROWS=100_000
    def __init__(self,audit,root):
        super().__init__(audit); self.root=Path(root).resolve()
        p=self._safe('manifest.json')
        self.manifest=json.loads(p.read_text(encoding='utf-8')); validate('manifest',self.manifest); timestamp(self.manifest['detected_at'])
    def _safe(self,name):
        p=self.root/name
        if p.is_symlink() or p.resolve().parent!=self.root or not p.is_file() or p.stat().st_size>self.MAX_BYTES:
            raise Refused('invalid, linked or oversized bundle file')
        return p
    def _fetch(self,source,params):
        name=self.manifest['sources'].get(source)
        if not name: return []
        p=self._safe(name); out=[]
        low=timestamp(params['since']) if 'since' in params else None
        high=timestamp(params['until']) if 'until' in params else None
        limit=params.get('limit',self.MAX_ROWS)
        if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=self.MAX_ROWS: raise Refused('invalid row limit')
        with p.open(encoding='utf-8') as f:
            for n,line in enumerate(f,1):
                if n>self.MAX_ROWS: raise Refused('too many records; export a smaller window')
                row=json.loads(line); ts,component=row.pop('ts'),row.pop('component'); dt=timestamp(ts)
                if not isinstance(component,str) or not component or len(component)>512: raise ValueError('invalid component')
                if source=='metrics' and (not isinstance(row.get('value'),(int,float)) or isinstance(row['value'],bool) or not math.isfinite(row['value'])): raise ValueError('invalid metric')
                if params.get('component') not in (None,component) or (low and dt<low) or (high and dt>high): continue
                # canonical UTC, fixed microseconds only when present
                ts=dt.isoformat().replace('+00:00','Z')
                out.append(Record(source,ts,component,row))
        out.sort(key=lambda r:(timestamp(r.ts),r.component)); return out[:limit]
