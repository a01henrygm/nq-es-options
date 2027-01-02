# The 3D globe

`qglobe.js` is the source of `frontend/vendor/qglobe.js`. After a change: `cd globe && npm install && npm run build`, and commit the built file too.
The apps ship the built file, so nothing here is needed to run Q DATA.

It uses three.js (MIT), d3-geo (ISC), topojson-client (ISC) and world-atlas (ISC, data from Natural Earth, public domain).
