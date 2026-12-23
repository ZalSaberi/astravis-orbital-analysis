Natural Earth 1:110m low-resolution country outlines, public domain; source: Natural Earth via pyogrio test fixture. https://www.naturalearthdata.com/about/terms-of-use/
Approximate geography only. Not a legal boundary or navigation product.

`tracking_earth.png` is a derived equirectangular raster of the same low-resolution Natural Earth polygons, with decorative ocean/land colours and a 30-degree graticule. It is not satellite imagery. Used for the tracking map and inverse orthographic sphere.

`blue_marble.jpg`: NASA Earth Observatory Blue Marble Next Generation, historical global composite, 5400 × 2700. The distributed copy is the `bmng.jpg` asset from basemap-data (MIT notice included in `BLUE-MARBLE-LICENSE.txt`). Source: https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/ . Not live imagery. Decorative lighting is applied by the renderer; no topographic displacement.

Optional dated imagery is requested from NASA GIBS using NOAA-20 VIIRS corrected reflectance true color, and cached locally under `data/earth_imagery/`. It may contain clouds, acquisition gaps, and latency. It is not a continuous live video stream. https://nasa-gibs.github.io/gibs-api-docs/access-basics/
