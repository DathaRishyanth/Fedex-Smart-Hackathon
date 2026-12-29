"""Read-only snapshot connector for the independent telemetry producer.

The only SQL issued is a small, parameterized SELECT allowlist. A snapshot is
held for the whole investigation, including parallel falsification queries.
"""
import json, sqlite3, threading
from pathlib import Path
from agent.connectors.base import Connector, Record, Refused
from agent.connectors.bundle import timestamp
from agent.package.validate import validate

def normalized(ts):
    return timestamp(ts).isoformat().replace('+00:00','Z')


class SQLiteConnector(Connector):
    def __init__(self,audit,root):
        super().__init__(audit)
        self.db=sqlite3.connect(Path(root).resolve().as_uri()+'?mode=ro',uri=True,check_same_thread=False,timeout=2)
        self._db_lock=threading.RLock()
        self.db.execute('PRAGMA query_only=ON')
        allowed={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_TRANSACTION}
        def auth(action,arg1,arg2,db,trigger):
            if action in allowed: return sqlite3.SQLITE_OK
            self.audit.log('denied_sql',f'{action}:{arg1}',allowed=False)
            return sqlite3.SQLITE_DENY
        self.db.set_authorizer(auth)
        try:
            self.db.execute('BEGIN')
            row=self.db.execute("SELECT value FROM meta WHERE name='manifest'").fetchone()
            if row is None: raise ValueError('telemetry not initialized')
            self.manifest=json.loads(row[0]); validate('manifest',self.manifest)
            self.manifest['detected_at'] = normalized(self.manifest['detected_at'])
        except BaseException:
            self.close(); raise
    def _fetch(self,source,params):
        query='SELECT ts,component,data FROM records WHERE source=?'; args=[source]
        if 'component' in params:
            query+=' AND component=?';args.append(params['component'])
        for field,op in [('since','>='),('until','<=')]:
            if field in params:
                query+=' AND ts '+op+' ?';args.append(timestamp(params[field]).isoformat(timespec='microseconds').replace('+00:00','Z'))
        limit=params.get('limit',100000)
        if type(limit) is not int or not 1<=limit<=100000: raise Refused('invalid row limit')
        query+=' ORDER BY ts,component,id LIMIT ?';args.append(limit+1)
        with self._db_lock: rows=self.db.execute(query,args).fetchall()
        if len(rows)>limit and 'limit' not in params: raise Refused('too many records; use a bounded export')
        return [Record(source,normalized(ts),component,json.loads(data)) for ts,component,data in rows[:limit]]
    def close(self): self.db.close()
