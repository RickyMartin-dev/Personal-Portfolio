# Plan: NYC God’s Eye View, small public V0

**Status:** planning only. No God’s Eye View code or infrastructure has been built.
**Prepared:** 2026-11-24
**Target:** New York City and nearby airspace, five boroughs, public portfolio visitors.

## Recommendation

Keep the experience on the public Personal Portfolio, with a small read-only Cloudflare Worker providing shared cached snapshots. GitHub Pages remains the UI host; it does not run scheduled jobs or have server CPU. The Worker performs the scheduled provider calls once for everyone, stores the latest normalized snapshot in Cloudflare KV, and serves that snapshot to the browser. Visitors must never call flight, weather, or transit providers directly.

Do not put this public feature behind the Vault's Cloudflare Access login. Keep the Vault's private agent lab and its AWS agent separate. This design adds no AWS services and can fit Cloudflare's free tier at modest traffic, subject to provider terms and current account usage.

## V0 product scope

Build a small 2D/2.5D NYC operations map, not a port of the full God’s Eye View application:

- One city-centered map with a restrained basemap and borough/airport context.
- Aircraft positions in a bounded NYC-area viewport; show callsign/altitude/heading only when the source provides it.
- A compact NYC forecast/current-weather panel with a visible source timestamp.
- Subway lines and station context, plus active service alerts. Defer moving train symbols until the feed parser and schedule are proven within free limits.
- Layer toggles, selected-feature details, source attribution, loading/error/stale states, mobile layout, keyboard-operable controls, and reduced-motion support.
- No chat agent, user accounts, user location collection, flight-history database, camera recording, or user-triggered provider requests.

Satellite/aerial imagery, live traffic-camera images, and RF/spectrum views are explicitly out of the first release. A conventional map basemap is not live satellite imagery. Add a layer only after its source, license, display rights, refresh frequency, cost, and attribution are confirmed.

## System shape

```text
Visitor
  │ one read-only snapshot request per page open / explicit refresh
  ▼
Static NYC map UI (GitHub Pages, Portfolio)
  │ GET /v1/snapshot
  ▼
Cloudflare Worker API ── reads one shared KV snapshot ──► browser
  ▲                                                        │
  │ scheduled provider fetches                             └─ draws map/layers
  ├── ADS-B aircraft source
  ├── NWS forecast source
  └── MTA service-alert source
        │
        └── normalize + timestamp + bounded response
             └── overwrite the shared KV snapshot
```

The Worker should have two narrow paths: a scheduled handler with a fixed list of upstream URLs, and a public read-only snapshot handler. It must not accept an arbitrary URL from the caller. A scheduled run fetches upstream data once, normalizes only the fields the map needs, writes one bounded snapshot, and retains the last good snapshot if a provider fails. The public endpoint returns that snapshot and freshness metadata; it never fans out to providers.

Use a single five-minute schedule for the initial build. That is 288 scheduled refreshes per day per provider, before retries. Do not add per-visitor polling by default; the page reads the shared cache when opened and can offer a manual refresh that still reads the cache. Consider 60-second updates only after measured demand, current provider terms, and Cloudflare account quotas are confirmed.

## Data/provider decisions and restrictions

| Layer | V0 source and use | Gate / behavior |
|---|---|---|
| Basemap | MapLibre GL JS rendering with a domain-restricted hosted vector style, provisionally MapTiler Free if its current terms permit this public portfolio use. | Current Free plan is $0 and lists 5,000 map sessions/month and 100,000 API requests/month; the service pauses after the free quota. Its terms restrict the Free plan to non-commercial use. Since a portfolio can also promote professional services, confirm eligibility before using it. Never enable the $30/month Flex plan without explicit approval. If the free terms do not fit, stop and choose an owner-approved provider or simplify the visual base. [MapTiler pricing](https://www.maptiler.com/cloud/pricing/), [MapTiler terms](https://www.maptiler.com/terms/cloud/). |
| Flights | ADS-B data from adsb.lol, queried by the Worker for a fixed NYC bounding area. Its public API documents 500 no-key requests/day per IP and ODbL 1.0 data. At a five-minute cadence, the nominal schedule is 288 requests/day. | Best-effort data, not safety/dispatch data. Attribute adsb.lol and comply with ODbL, including any share-alike obligations for a derived database. Keep a hard daily invocation cap, no unbounded retry, honor `429`/`Retry-After`, and show the last successful timestamp when data goes stale. A free adhoc key requires a request and is not assumed. [adsb.lol API and limits](https://www.adsb.lol/docs/open-data/api), [key request/terms](https://www.adsb.lol/request). |
| Flights alternative | Do not use OpenSky's public REST API in a live portfolio product unless OpenSky grants written permission. | Its current terms say any operational REST use in a live product/service/automated system requires a written license, regardless of nonprofit status; its nominal anonymous credits do not override that restriction. [OpenSky terms](https://opensky-network.org/about/terms-of-use), [API credit limits](https://openskynetwork.github.io/opensky-api/rest.html). |
| Weather | National Weather Service `api.weather.gov`: resolve the NYC point/grid once, then cache a forecast request. | NWS information is public domain unless specifically marked otherwise. Display source and timestamp and avoid implying NOAA endorsement. Cache according to response headers and refresh around every 10–15 minutes, not per visitor. [NWS API](https://www.weather.gov/documentation/services-web-api), [NWS data disclaimer](https://www.weather.gov/disclaimer/). |
| Transit | MTA GTFS static routes/stations plus its free real-time service-alert feed, under the MTA feed terms. | MTA currently states feeds are free and API keys/accounts are not required, subject to its terms. Keep V0 to static line/station geometry and alerts. Recheck the agreement and choose exact subway feed URLs before building. [MTA Realtime Data Feeds](https://api.mta.info/), [MTA developer terms](https://www.mta.info/developers/terms-and-conditions). |
| Cameras | None in V0; link out to the official 511NY/NYC DOT viewer if useful. | NYC DOT says developers must contact it and sign a data-sharing agreement to access the camera feed. Do not scrape the public viewer or mirror image URLs. Add NYC DOT camera images only after written access and permitted-use terms are confirmed. [NYC DOT data feeds](https://www.nyc.gov/html/dot/html/about/datafeeds.shtml), [camera information](https://www.nyc.gov/html/dot/html/motorist/atis.shtml). |
| Imagery | No aerial/satellite overlay in V0; use the chosen licensed basemap only. | Satellite, Street View, and 3D imagery have separate provider rights and often per-use billing. Choose an imagery provider and verify display/caching restrictions before implementing. |
| RF | None in V0. | Do not imply a citywide RF picture from data that does not exist. A future RF layer must specify a lawful, openly licensed source and represent its coverage/uncertainty honestly; do not add collection or transmitting hardware as part of this web feature. |

## Hosting, data freshness, and cost controls

- GitHub Pages serves the static UI. Map drawing and interaction run on each visitor's device.
- Cloudflare Worker Free provides the narrow API and five-minute schedule. Current Worker Free documentation lists 100,000 requests/day, 10 ms CPU per HTTP or Cron invocation, 128 MB isolate memory, 50 subrequests per invocation, and five Cron Triggers per account. The small scheduled fetch/normalize/write job must be profiled against the 10 ms CPU limit; waiting for upstream network responses is not CPU time. [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/).
- Cloudflare KV Free currently lists 100,000 reads/day, 1,000 writes/day, and 1 GB stored. One combined snapshot write per five-minute run is 288 writes/day; one KV read per page open consumes one read per visitor. These quotas are account-wide and shared with any other Worker/KV use. [Workers pricing and KV quotas](https://developers.cloudflare.com/workers/platform/pricing/).
- Avoid AWS, paid map plans, Google Maps, Google Street View, paid imagery, Durable Objects, databases, and stored historical tracks in V0.
- Estimated incremental infrastructure cost is $0/month if Cloudflare Free and an eligible free basemap plan cover usage. This is not guaranteed: map-provider eligibility/quotas, existing Cloudflare account usage, and future policy changes matter. Do not add a paid fallback. When any provider quota or Cloudflare free limit is reached, preserve static site availability and show stale/unavailable layer state.
- Cloudflare Worker request usage grows with public visitors because each snapshot HTTP request invokes the Worker. Upstream calls are shared and scheduled, rather than multiplied by page visitors. A visitor refreshing the page does not cause a provider fetch.

## Security, privacy, and reliability requirements

- Upstreams and query bounds are constants in server-side Worker code; never proxy a browser-supplied URL, coordinates, or provider path.
- Return only a small allowlisted JSON schema; cap provider response bytes, records, and output size. Drop fields not used by the map, including personal/identity metadata.
- No credentials in the client bundle. If a basemap uses a key, restrict it to the portfolio origin and enforce provider quota/spend controls.
- No user accounts, chat content, precise visitor location, or per-user tracking. Avoid analytics beyond aggregate Worker counts.
- Use bounded timeouts and at most one retry with backoff. Keep last-good cached data with `fetched_at`, `source_timestamp`, `stale_after`, and a provider status. Never make every viewer a retry worker.
- Respect upstream attribution and license notices in the interface, plus a linked Data Sources page. Preserve ODbL obligations if ADS-B-derived data is exposed.
- Treat positions as delayed/incomplete observations, label the age, and state clearly that the map is for demonstration/education and not operational aviation or emergency use.

## Implementation sequence

1. **Preflight:** confirm portfolio visibility/business-use context for the basemap terms; confirm ADS-B attribution/ODbL presentation; review MTA current feed terms; settle the NYC bounding box, initial layers, and stale thresholds. Recheck all provider rules immediately before coding.
2. **Small UI shell:** create an isolated page/section with a map viewport, layer controls, source line, data freshness, and resilient empty/error states. Preserve the existing Portfolio style and mobile navigation. Use only a small MapLibre bundle; do not import all of God's Eye View.
3. **Worker cache/API:** implement fixed upstream adapters, the scheduled combined snapshot, schema validation and byte/record caps, KV cache, stale fallback, and a single read-only GET. Add an environment-specific test binding so local tests never call real providers.
4. **Layers:** add static NYC routes/stations, alerts, bounded aircraft, and NWS forecast one at a time. Add attribution and timestamps beside each. Keep imagery, cameras, RF, and moving transit positions disabled until a separate review.
5. **CI/release:** test front-end rendering with fixtures, Worker normalization and caps, stale/error fallback, no arbitrary URL forwarding, mobile/keyboard behavior, and final artifact size. Add Worker Terraform/Wrangler configuration under this repository and deploy only through the approved `develop` path. Keep Worker configuration independent of Vault resources and Cloudflare Access.
6. **Pilot/acceptance:** deploy a preview, inspect NYC coverage and stale states on desktop/phone, measure requests and Worker CPU, verify map-provider analytics and Cloudflare usage, then enable production after terms/cost are confirmed.

## Acceptance criteria

- The public portfolio shows an NYC-only map with the agreed V0 layers; no login is required and no Vault/AWS agent resource is used.
- All visitors read one shared cached data snapshot; provider calls occur on the schedule, not once per visitor.
- The page labels each source and freshness, handles missing/stale/rate-limited sources without breaking the map, and never fabricates live/complete coverage.
- Provider calls are fixed, bounded, server-side, and covered by tests; browser code contains no provider credentials.
- The bundle stays comfortably below the GitHub Pages 1 GB published-site limit; the existing 389 MB `resources/gods-eye-view/` source tree is not copied wholesale into the deployed site.
- The map remains usable on mobile, keyboard accessible, and consistent with the Portfolio design tokens.
- Free-tier limits and provider terms are checked again at implementation time. A plan that requires a recurring paid plan is not applied without explicit owner approval.

## Existing source repository notes

`resources/gods-eye-view/` is an approximately 389 MB full Vue/Cesium application with many provider-specific layers. Its own `DATA_SOURCES.md` states that the code license does not grant rights to third-party data or imagery. It lists OpenSky under non-commercial research/education terms and Google Maps/Streets as requiring a user key and billing. Treat this repository as a reference for interaction ideas and source research; do not copy the full dependency tree, data caches, provider adapters, or all UI into the public Portfolio. Reuse only small, reviewed pieces after checking the source license and the source-specific data terms.

## Official references checked 2026-11-24

- [Cloudflare Workers limits](https://developers.cloudflare.com/workers/platform/limits/)
- [Cloudflare Workers pricing/KV quotas](https://developers.cloudflare.com/workers/platform/pricing/)
- [Cloudflare Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/)
- [MapTiler pricing](https://www.maptiler.com/cloud/pricing/) and [terms](https://www.maptiler.com/terms/cloud/)
- [adsb.lol API](https://www.adsb.lol/docs/open-data/api)
- [OpenSky terms](https://opensky-network.org/about/terms-of-use)
- [NWS API](https://www.weather.gov/documentation/services-web-api) and [data disclaimer](https://www.weather.gov/disclaimer/)
- [MTA Realtime feeds](https://api.mta.info/) and [MTA terms](https://www.mta.info/developers/terms-and-conditions)
- [NYC DOT data feeds](https://www.nyc.gov/html/dot/html/about/datafeeds.shtml)
