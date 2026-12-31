# Assets

The railway illustration, reduced-motion version and Reclaim pin mark are original SVG artwork. The twelve seed examples are fictional. The photos illustrate the item categories and do not document events in Sri Lanka.

The Sri Lanka outline in static/island.json is extracted from [Natural Earth 1:50m country boundaries](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/). Approximate town coordinates are in reports/catalog.py. The bundled Leaflet distribution includes its licence. The optional development source map reference has been removed.

The DM Sans and Fraunces font licences are in static/fonts. The icons are from Lucide, with attribution in static/lucide-LICENSE.txt.

## Unsplash sample images

These are used in the example board. See the [Unsplash licence](https://unsplash.com/license). The links below point to the image sources.

- [backpack](https://images.unsplash.com/photo-1553062407-98eeb64c6a62)
- [headphones](https://images.unsplash.com/photo-1505740420928-5e560c06d30e)
- [camera](https://images.unsplash.com/photo-1516035069371-29a1b244cc32)
- [glasses](https://images.unsplash.com/photo-1511499767150-a48a237f0083)
- [watch](https://images.unsplash.com/photo-1524805444758-089113d48a6d)
- [wallet](https://images.unsplash.com/photo-1627123424574-724758594e93)
- [phone](https://images.unsplash.com/photo-1511707171634-5f897ff02aa9)
- [bag](https://images.unsplash.com/photo-1548036328-c9fa89d128fa)
- [shoes](https://images.unsplash.com/photo-1542291026-7eec264c27ff)
- [dog](https://images.unsplash.com/photo-1552053831-71594a27632d)
- [book](https://images.unsplash.com/photo-1544947950-fa07a98d237f)
- [airpods](https://images.unsplash.com/photo-1600294037681-c80b4cb5b434)

## Street map

The offline map database in static/atlas.js is derived from © OpenStreetMap contributors, available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [copyright and attribution](https://www.openstreetmap.org/copyright) and the [Geofabrik Sri Lanka extract](https://download.geofabrik.de/asia/sri-lanka.html). The database is supplied under ODbL 1.0. The standalone preview embeds that same database. It is a simplified subset for browsing reports, unsuitable for navigation.

The atlasData string contains base64 encoded gzip JSON. The two arrays contain geometry and place labels. Coordinates are integer longitude and latitude offsets from 80° E and 7° N in units of 0.00001 degrees. Geometry starts with a class number followed by coordinate pairs. Classes 0 to 8 represent green areas, local roads, tertiary roads, secondary roads, main roads, water bodies, rivers, railway and coastline. Label fields are x, y, name and minimum display zoom. See static/cartography.js for the renderer. The web version also requests visible raster tiles from OpenStreetMap. Review provider capacity and usage terms before a high-traffic rollout.
