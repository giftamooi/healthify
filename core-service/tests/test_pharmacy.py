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


def test_busy_server_with_remark_is_not_empty_result(monkeypatch):
    """Overpass sibuk membalas 200 + remark + daftar kosong. Harus coba server berikutnya."""
    replies = [
        {"remark": "runtime error: Query timed out", "elements": []},
        {"elements": [{"type": "node", "id": 9, "lat": -6.89, "lon": 107.61, "tags": {"name": "Kimia"}}]},
    ]

    class Resp:
        def __init__(self, body):
            self.body = body

        def raise_for_status(self):
            pass

        def json(self):
            return self.body

    pharmacy._cache.clear()
    monkeypatch.setattr(pharmacy.httpx, "post", lambda url, **kw: Resp(replies.pop(0)))
    out = pharmacy.nearby(-6.8, 107.6, 3000)
    assert [p["id"] for p in out] == ["node-9"]
    pharmacy._cache.clear()


def test_empty_result_is_cached_only_briefly(monkeypatch):
    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"elements": []}

    pharmacy._cache.clear()
    monkeypatch.setattr(pharmacy.httpx, "post", lambda url, **kw: Resp())
    assert pharmacy.nearby(-6.7, 107.5, 3000) == []
    saved_at = pharmacy._cache[(-6.7, 107.5, 3000)][0]
    left = pharmacy.CACHE_TTL_SECONDS - (pharmacy.time.time() - saved_at)
    assert left <= pharmacy.EMPTY_TTL_SECONDS + 1
    pharmacy._cache.clear()


def test_nearest_widens_to_10_km_when_radius_empty(monkeypatch):
    calls = []

    def fake_nearby(lat, lon, radius_m):
        calls.append(radius_m)
        return [] if radius_m == 3000 else [{"id": "node-1", "name": "Jauh", "distance_km": 6.2}]

    monkeypatch.setattr(pharmacy, "nearby", fake_nearby)
    items, used = pharmacy.nearest(-6.89, 107.61, 3000)
    assert calls == [3000, 10000] and used == 10000 and items[0]["name"] == "Jauh"


def test_nearest_keeps_radius_when_found(monkeypatch):
    monkeypatch.setattr(pharmacy, "nearby", lambda lat, lon, r: [{"id": "node-1"}])
    assert pharmacy.nearest(-6.89, 107.61, 3000) == ([{"id": "node-1"}], 3000)
