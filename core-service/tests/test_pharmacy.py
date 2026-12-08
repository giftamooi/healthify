"""Tes anti-corruption layer OpenStreetMap: format Overpass -> apotek Healthify."""
import httpx

from app import pharmacy


def test_parse_nodes_and_ways_sorted_by_distance():
    elements = [
        {"type": "way", "id": 2, "center": {"lat": -6.90, "lon": 107.62}, "tags": {"amenity": "pharmacy", "name": "Jauh"}},
        {"type": "node", "id": 1, "lat": -6.891, "lon": 107.611,
         "tags": {"name": "Dekat", "addr:street": "Jl. Dago", "addr:housenumber": "5", "opening_hours": "24/7"}},
        {"type": "node", "id": 3, "tags": {"name": "Tanpa koordinat"}},
    ]
    out = pharmacy.parse_elements(elements, -6.89, 107.61)
    assert [p["id"] for p in out] == ["node-1", "way-2"]
    assert out[0]["address"] == "Jl. Dago No. 5" and out[0]["open_24h"] is True
    assert out[1]["name"] == "Jauh" and out[1]["opening_hours"] is None


def test_falls_back_to_second_server(monkeypatch):
    calls = []

    class Resp:
        def __init__(self, ok):
            self.ok = ok

        def raise_for_status(self):
            if not self.ok:
                raise httpx.HTTPStatusError("502", request=None, response=None)

        def json(self):
            return {"elements": [{"type": "node", "id": 7, "lat": -6.89, "lon": 107.61, "tags": {"name": "A"}}]}

    def fake_post(url, **kw):
        calls.append(url)
        return Resp(ok=len(calls) > 1)

    pharmacy._cache.clear()
    monkeypatch.setattr(pharmacy.httpx, "post", fake_post)
    out = pharmacy.nearby(-6.89, 107.61, 3000)
    assert len(calls) == 2 and out[0]["id"] == "node-7"
