"""Durable per-candidate assessment; discovery is never an availability decision."""
import hashlib
import json
from datetime import datetime, timezone

from travel_crawlers.core.serialization import utc
from .normalize import fresh

SCHEMA = '''CREATE TABLE IF NOT EXISTS qualification(
 id TEXT PRIMARY KEY,version TEXT NOT NULL,source_at TEXT,source_hash TEXT,
 membership_hash TEXT NOT NULL,checked_at TEXT NOT NULL,status TEXT NOT NULL,
 reasons TEXT NOT NULL,catalog_saved INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS retired_trips(id TEXT PRIMARY KEY,target TEXT NOT NULL,
 http_status INTEGER NOT NULL,observed_at TEXT NOT NULL,hash TEXT NOT NULL);
'''


def membership(row):
    value = json.loads(row['listing_json']) if row['listing_json'] else None
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def reusable(row, decision, version, now):
    return bool(decision and decision['version'] == version
                and decision['source_at'] == row['detail_at']
                and decision['membership_hash'] == membership(row)
                and fresh(decision['checked_at'], now)
                and datetime.fromisoformat(decision['checked_at']).date() == now.date()
                and decision['status']!='stale'
                and (decision['status'] in {'failed','retired'} or decision['catalog_saved'])
                and (decision['status'] != 'approved'
                     or fresh(row['listing_at'], now) and fresh(row['detail_at'], now)))


class Qualification:
    def __init__(self, store, version):
        self.store, self.version = store, version

    def decision(self, id):
        return self.store.db.execute('SELECT * FROM qualification WHERE id=?', (id,)).fetchone()

    def due(self, row, *, force=False, now=None):
        return force or not reusable(row, self.decision(row['id']), self.version,
                                     now or datetime.now(timezone.utc))

    def record(self, id, bundle=None, *, error=None):
        row = self.store.get(id)
        reasons = [error] if error else bundle.product.extra_attributes['qualification']
        if error:
            status = 'failed'
        elif bundle.product.currently_offered:
            status = 'approved'
        elif ('service_not_tour' in reasons or 'no_enabled_matching_registration' in reasons
              or any(o.availability_status in {'sold_out','expired'} for o in bundle.offers)
              or 'no_future_departure' in reasons and any(d.start for d in bundle.departures)):
            status = 'rejected'
        elif 'stale_or_unverified_capture' in reasons:
            status = 'stale'
        elif 'no_matching_primary_listing' in reasons:
            status = 'source_incomplete'
        elif any(r in reasons for r in ('needs_semantic_review', 'needs_accommodation_review')):
            status = 'pending_review'
        elif any(r.startswith('source_conflict_') for r in reasons):
            status = 'source_conflict'
        else:
            status = 'source_incomplete'
        source_hash = None
        if bundle:
            source_hash = next(s.raw_payload['source_sha256'] for s in bundle.sources
                               if s.source_type == 'detail_page')
        with self.store.db:
            self.store.db.execute('''INSERT OR REPLACE INTO qualification
                VALUES(?,?,?,?,?,?,?,?,0)''', (id, self.version, row['detail_at'], source_hash,
                membership(row), utc(), status, json.dumps(reasons, ensure_ascii=False)))

    def persisted(self, id):
        with self.store.db:
            self.store.db.execute('UPDATE qualification SET catalog_saved=1 WHERE id=?', (id,))

    def retired(self,id,error):
        row=self.store.get(id);at=utc()
        digest=hashlib.sha256(json.dumps({'target':error.target,'status':error.status},sort_keys=True).encode()).hexdigest()
        with self.store.db:
            self.store.db.execute('INSERT OR REPLACE INTO retired_trips VALUES(?,?,?,?,?)',
                                  (id,error.target,error.status,at,digest))
            self.store.db.execute('INSERT OR REPLACE INTO qualification VALUES(?,?,?,?,?,?,?,?,0)',
                (id,self.version,row['detail_at'],digest,membership(row),at,'retired',json.dumps(['trip_redirected_to_retired_target'])))
            self.store.db.execute("UPDATE units SET status='retired',error=NULL WHERE id=?",(id,))

    def summary(self, *, now=None):
        now = now or datetime.now(timezone.utc)
        result = {'candidates': 0, 'examined': 0, 'unexamined': 0, 'due': 0,
                  'catalog_saved': 0, 'states': {}}
        for ref in self.store.rows(archive_only=False):
            row = self.store.get(ref['id']); decision = self.decision(row['id'])
            result['candidates'] += 1
            if not decision:
                result['unexamined'] += 1
            else:
                result['examined'] += 1
                state = decision['status']
                result['states'][state] = result['states'].get(state, 0) + 1
                result['catalog_saved'] += bool(decision['catalog_saved'])
            if not reusable(row, decision, self.version, now):
                result['due'] += 1
        result['complete'] = not result['due'] and not any(
            result['states'].get(s, 0) for s in ('failed', 'pending_review', 'stale'))
        return result
