from travel_crawlers.core.places import resolve
FILTERS={'origin_city':'exact','destination':'exact','dates':'exact','duration':'exact','price':'partial','stars':'partial','meal_plan':'partial','transport':'exact','availability':'exact','live_quote':False}
def origin_city(location):
 return resolve([location.city,location.code] if location and location.city else [],kind='city')
def visited_regions(bundle):
 values=[]
 for stop in bundle.product.destination_stops:
  p=resolve([stop.name,stop.code] if stop else [],kind='city')
  if p: values.append(p)
 return values
def trip_kind(bundle,duration,departures,modes,stays): return 'package'
def base_line(line): return line.traveler_category=='adult' and line.charge_basis=='per_person'
