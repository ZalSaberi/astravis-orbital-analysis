"""Read-only summary of local catalog results; never contacts the network."""
from collections import Counter
from catalog import Catalog,utc_now

def summarize_catalog(root, query):
    cat=Catalog(root/'data/catalog.sqlite3'); q=query.strip().casefold(); now=utc_now()
    records=cat.records(); latest=cat.search(q); ids={r.catalog_id for r in latest}
    matched=[r for r in records if r.catalog_id in ids]
    return dict(objects=len(cat.records(latest=True)),records=len(records),matches=len(latest),matching_records=len(matched),
                formats=Counter(r.format for r in matched),ages=Counter(r.status(now) for r in latest),query=query.strip())
