// Two interchangeable map back ends. The rest of the app only uses this interface:
//   polygon(points, { fill })            points: [{ lat, lng }]
//   polyline(points, { color, weight, dash })
//   marker(point, element, z) -> { move(point) }     element: any DOM node, centred by CSS
//   setBase('city' | 'osm')              street tiles on or off
//   fit([southWest, northEast])
//   clear()

/** Default: Leaflet with OpenStreetMap tiles. Free, no key. */
export class LeafletProvider {
  constructor(el) {
    this.map = L.map(el, { zoomSnap: 0, wheelPxPerZoomLevel: 120, scrollWheelZoom: false, maxZoom: 20 });
    this.map.attributionControl.setPrefix(false);
    this.layer = L.layerGroup().addTo(this.map);
    this.tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxNativeZoom: 19, maxZoom: 20,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    });
  }
  polygon(points, { fill }) { L.polygon(points, { stroke: false, fillColor: fill, fillOpacity: 1, interactive: false }).addTo(this.layer); }
  polyline(points, { color, weight = 4, dash }) {
    L.polyline(points, { color, weight, dashArray: dash, smoothFactor: 0, lineCap: 'round', interactive: false }).addTo(this.layer);
  }
  marker(point, element, z = 0) {
    const icon = L.divIcon({ html: element, className: 'm0', iconSize: [0, 0] });
    const m = L.marker(point, { icon, zIndexOffset: z, interactive: false, keyboard: false }).addTo(this.layer);
    return { move: (p) => m.setLatLng(p) };
  }
  setBase(name) { if (name === 'osm') this.tiles.addTo(this.map); else this.tiles.remove(); }
  fit(bounds) {
    this.map.invalidateSize({ animate: false });
    this.map.fitBounds(bounds.map((p) => [p.lat, p.lng]), { padding: [6, 6], animate: false });
  }
  clear() { this.layer.clearLayers(); }
}

/** Option: Google Maps JavaScript API. Set googleMapsKey in config.js (billing account needed). */
export class GoogleProvider {
  static async create(el, key) {
    await new Promise((resolve, reject) => {
      window.__googleMapsReady = resolve;
      const s = document.createElement('script');
      s.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(key)}&v=weekly&loading=async&libraries=marker&callback=__googleMapsReady`;
      s.onerror = () => reject(new Error('Google Maps did not load'));
      document.head.append(s);
    });
    const p = new GoogleProvider();
    p.items = [];
    p.map = new google.maps.Map(el, { mapId: 'DEMO_MAP_ID', isFractionalZoomEnabled: true, streetViewControl: false,
      mapTypeControl: false, center: { lat: 0, lng: 0 }, zoom: 2 });
    return p;
  }
  polygon(paths, { fill }) {
    this.items.push(new google.maps.Polygon({ map: this.map, paths, strokeWeight: 0, fillColor: fill, fillOpacity: 1, clickable: false }));
  }
  polyline(path, { color, weight = 4 }) {
    this.items.push(new google.maps.Polyline({ map: this.map, path, strokeColor: color, strokeWeight: weight, clickable: false }));
  }
  marker(position, element, z = 0) {
    const holder = document.createElement('div');       // zero-size box, so CSS centring works
    holder.style.cssText = 'width:0;height:0'; holder.append(element);
    const m = new google.maps.marker.AdvancedMarkerElement({ map: this.map, position, content: holder, zIndex: z });
    this.items.push(m);
    return { move: (p) => { m.position = p; } };
  }
  setBase() {}                                          // Google always shows its own streets
  fit([sw, ne]) { this.map.fitBounds(new google.maps.LatLngBounds(sw, ne), 6); }
  clear() { for (const i of this.items) { if (i.setMap) i.setMap(null); else i.map = null; } this.items = []; }
}
