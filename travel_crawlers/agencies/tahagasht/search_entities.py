"""Normalize captured dated search responses offline; no website requests."""

import argparse
import gzip
import json
import sqlite3
from pathlib import Path

from travel_crawlers.core.serialization import jsdump, redact

from .config import DEFAULT_DB

SCHEMA = '''
CREATE TABLE IF NOT EXISTS dated_flight_offers(
 observation_id INTEGER REFERENCES network_observations(id) ON DELETE CASCADE,
 ordinal INTEGER, search_kind TEXT REFERENCES dated_search_examples(kind),
 sequence_number INTEGER, direction TEXT, price_type TEXT, airline_code TEXT,
 total_amount_decimal TEXT, currency TEXT, observed_at TEXT, data_json TEXT,
 PRIMARY KEY(observation_id,ordinal));
CREATE TABLE IF NOT EXISTS dated_flight_segments(
 observation_id INTEGER,offer_ordinal INTEGER,leg_ordinal INTEGER,segment_ordinal INTEGER,
 departure_airport TEXT,arrival_airport TEXT,departure_datetime TEXT,arrival_datetime TEXT,
 flight_number TEXT,airline_code TEXT,duration TEXT,stops INTEGER,data_json TEXT,
 PRIMARY KEY(observation_id,offer_ordinal,leg_ordinal,segment_ordinal),
 FOREIGN KEY(observation_id,offer_ordinal) REFERENCES dated_flight_offers(observation_id,ordinal) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS dated_hotel_offers(
 observation_id INTEGER REFERENCES network_observations(id) ON DELETE CASCADE,
 ordinal INTEGER, search_kind TEXT REFERENCES dated_search_examples(kind),
 hotel_code TEXT,name TEXT,address TEXT,stars TEXT,latitude TEXT,longitude TEXT,image_url TEXT,
 status TEXT,final_amount_decimal TEXT,currency TEXT,observed_at TEXT,data_json TEXT,
 PRIMARY KEY(observation_id,ordinal));
'''


def normalize(db):
    db.executescript(SCHEMA)
    with db:
        db.execute('DELETE FROM dated_flight_segments')
        db.execute('DELETE FROM dated_flight_offers')
        db.execute('DELETE FROM dated_hotel_offers')
        for id_,url,body,observed_at in db.execute('''SELECT id,url,response_body_gzip,observed_at
          FROM network_observations WHERE response_body_gzip IS NOT NULL
          AND (url LIKE '%/rest/airlowfaresearchasyncresult' OR url LIKE '%/rest/hotelsearch')''').fetchall():
            payload=json.loads(gzip.decompress(body))
            items=payload.get('items',{})
            if not isinstance(items,dict):
                continue
            if url.endswith('/airlowfaresearchasyncresult'):
                # Poll responses are incremental chunks. Sequence numbers restart
                # across suppliers, so they cannot serve as global identifiers.
                for i,offer in enumerate(items.get('pricedItineraries',[])):
                    pricing=offer.get('pricingInfo',{})
                    total=pricing.get('itinTotalFare',{}).get('totalFare',{})
                    db.execute('INSERT INTO dated_flight_offers VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                        (id_,i,'flight',offer.get('sequenceNumber'),offer.get('directionInd'),pricing.get('priceType'),
                         pricing.get('validatingAirlineCode'),str(total['amount']) if 'amount' in total else None,
                         total.get('currency'),observed_at,jsdump(redact(offer))))
                    for leg,option in enumerate(offer.get('originDestinationOptions',[])):
                        for segment,s in enumerate(option.get('flightSegments',[])):
                            db.execute('INSERT INTO dated_flight_segments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                (id_,i,leg,segment,s.get('departureAirport',{}).get('code'),s.get('arrivalAirport',{}).get('code'),
                                 s.get('departureDateTime'),s.get('arrivalDateTime'),s.get('flightNumber'),
                                 s.get('airline',{}).get('operating',{}).get('code'),s.get('duration'),s.get('numberOfStops'),jsdump(redact(s))))
            elif url.endswith('/hotelsearch'):
                for i,hotel in enumerate(items.get('hotelStays',[])):
                    info=hotel.get('basicPropertyInfo',{})
                    position=info.get('position',{})
                    price=hotel.get('minPrice',{})
                    db.execute('INSERT INTO dated_hotel_offers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (id_,i,'hotel',info.get('hotelCode'),info.get('hotelName'),info.get('address'),info.get('rate'),
                         position.get('latitude'),position.get('longitude'),info.get('pictureUrl'),hotel.get('status'),
                         str(price['finalAmount']) if 'finalAmount' in price else None,price.get('currency'),observed_at,jsdump(redact(hotel))))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=DEFAULT_DB)
    args=parser.parse_args(argv)
    db=sqlite3.connect(args.db,timeout=30)
    db.execute('PRAGMA foreign_keys=ON')
    normalize(db)
    print(jsdump({t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in
        ['dated_flight_offers','dated_flight_segments','dated_hotel_offers']}))
    db.close()


if __name__=='__main__':
    main()
