"""Places from Overpass, always mocked with `httpx.MockTransport` (never a real request)."""

from urllib.parse import parse_qs

import httpx
import pytest

from app.core.config import settings
from app.schemas.play_area import PlaceKind
from app.services import osm_places
from app.services.http import ExternalServiceError
from app.services.osm_places import build_query, fetch_places, kind_for, parse_elements
from tests.factories import OVERPASS_SAMPLE, square


@pytest.mark.parametrize(
    ("tags", "kind"),
    [
        ({"leisure": "playground"}, PlaceKind.PLAYGROUND),
        ({"leisure": "park"}, PlaceKind.PARK),
        ({"leisure": "pitch", "sport": "soccer"}, PlaceKind.PITCH),
        ({"leisure": "picnic_table"}, PlaceKind.PICNIC_TABLE),
        ({"tourism": "picnic_site"}, PlaceKind.PICNIC_TABLE),
        ({"amenity": "bench"}, PlaceKind.BENCH),
        ({"amenity": "fountain"}, PlaceKind.FOUNTAIN),
        ({"place": "square"}, PlaceKind.SQUARE),
        ({"natural": "tree", "name": "De Oude Linde"}, PlaceKind.TREE),
        ({"natural": "tree"}, None),
        ({"natural": "tree", "name": ""}, None),
        ({"amenity": "parking"}, None),
        ({}, None),
    ],
)
def test_kind_for_tags(tags, kind):
    assert kind_for(tags) == kind


def test_parse_the_sample():
    places = {p.osm_id: p for p in parse_elements(OVERPASS_SAMPLE)}
    # The tree without a name is skipped; the fountain outside the boundary is kept here (merge skips it)
    assert set(places) == {"way/1001", "node/2001", "node/3001", "node/4001"}
    playground = places["way/1001"]
    assert (playground.name, playground.kind) == ("Speeltuin De Wilg", PlaceKind.PLAYGROUND)
    assert (playground.lat, playground.lon) == (52.0908, 5.1215)  # the center of the way
    bench = places["node/2001"]
    assert (bench.name, bench.kind) == ("Bankje", PlaceKind.BENCH)  # no name: the Dutch label
    assert places["node/3001"].kind is PlaceKind.TREE


def test_parse_skips_elements_without_a_position_and_cuts_long_names():
    data = {
        "elements": [
            {"type": "way", "id": 1, "tags": {"leisure": "park"}},
            {
                "type": "node",
                "id": 2,
                "lat": 52.09,
                "lon": 5.12,
                "tags": {"leisure": "park", "name": "x" * 150},
            },
        ]
    }
    (park,) = parse_elements(data)
    assert park.osm_id == "node/2"
    assert len(park.name) == 100


def test_every_kind_it_fetches_has_a_default_name():
    assert {kind for _, _, kind in osm_places.TAG_KINDS} == set(osm_places.DEFAULT_NAMES)


def test_query_filters_on_the_boundary_in_lat_lon_order():
    query = build_query(square())
    assert query.startswith("[out:json]")
    assert query.rstrip().endswith("out center;")
    assert 'poly:"52.0898 5.12 52.0898 5.1229 52.0916 5.1229 52.0916 5.12"' in query
    for fragment in ("playground", "park", "pitch", "picnic_table", "picnic_site", "bench", "fountain"):
        assert fragment in query
    assert '["place"="square"]' in query
    assert '["natural"="tree"]["name"]' in query


async def test_fetch_posts_the_query_to_overpass():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=OVERPASS_SAMPLE)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        places = await fetch_places(square(), http)

    assert len(places) == 4
    (request,) = seen
    assert request.method == "POST"
    assert str(request.url) == settings.OVERPASS_URLS[0]
    assert request.headers["User-Agent"] == settings.OSM_USER_AGENT
    # A busy Overpass first queues the query; 30 s was not enough in practice
    assert request.extensions["timeout"]["read"] == osm_places.TIMEOUT_S == 60.0
    assert parse_qs(request.content.decode())["data"] == [build_query(square())]


def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("too slow", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(504, text="Gateway Timeout"),
        lambda _: httpx.Response(429, text="Too Many Requests"),
        lambda _: httpx.Response(200, text="<html>runtime error</html>"),
        lambda _: httpx.Response(200, json=[]),
        lambda _: httpx.Response(200, json={"remark": "no elements"}),
        lambda _: httpx.Response(
            200, json={"elements": [{"lat": 1, "lon": 2, "tags": {"amenity": "bench"}}]}
        ),
        _timeout,
    ],
    ids=["504", "429", "no-json", "list", "no-elements", "no-id", "timeout"],
)
async def test_failures_raise_external_service_error(handler):
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        with pytest.raises(ExternalServiceError):
            await fetch_places(square(), http)
