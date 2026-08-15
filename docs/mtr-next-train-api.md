# Hong Kong MTR Next Train API

Investigation notes for capturing the next MTR train from the public open data APIs. MTR does not publish an OpenAPI/Swagger file; the reconstructed contract is in [`openapi/mtr-next-train.yaml`](../openapi/mtr-next-train.yaml).

Intellectual property of the live data and official PDFs belongs to **MTR Corporation Limited**, published through [DATA.GOV.HK](https://data.gov.hk/en-data/dataset/mtr-data2-nexttrain-data). Use is free for commercial and non-commercial purposes if you attribute MTR and DATA.GOV.HK and follow the [terms](https://data.gov.hk/en/terms-and-conditions).

## What to call

| Mode | Endpoint | Identity |
| --- | --- | --- |
| Heavy rail (10 lines) | `GET https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php` | `line` + `sta` (3-letter codes) |
| Light Rail | `GET https://rt.data.gov.hk/v1/transport/mtr/lrt/getSchedule` | numeric `station_id` |

This is the API that answers “when is the next train?” for MTR heavy rail. There is no key, token, or registration.

Example:

```text
https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php?line=TWL&sta=ADM&lang=EN
```

Take `data["TWL-ADM"].UP[0]` and `.DOWN[0]` (sequence `"1"`). `ttnt` is minutes until that train; `time` is the Hong Kong-local arrival/departure clock time.

## Official documents

| Document | URL | Version |
| --- | --- | --- |
| Dataset page | https://data.gov.hk/en-data/dataset/mtr-data2-nexttrain-data | last updated 2025-03-13 |
| API specification | https://opendata.mtr.com.hk/doc/Next_Train_API_Spec_v1.7.pdf | 1.7, 13 March 2025 |
| Data dictionary | https://opendata.mtr.com.hk/doc/Next_Train_DataDictionary_v1.7.pdf | 1.7, 13 March 2025 |
| Station catalogue CSV | https://opendata.mtr.com.hk/data/mtr_lines_and_stations.csv | snapshot used 2026-08-15 |
| Light Rail spec | https://opendata.mtr.com.hk/doc/LR_Next_Train_API_Spec_v1.1.pdf | 1.1, 28 April 2026 |

The PDF spec grew line by line: AEL/TCL/TKL (2019) → TML → EAL → SIL → TWL → ISL → KTL → DRL (March 2025).

## Heavy-rail request

Required query parameters:

- `line` — line code
- `sta` — station code on that line

Optional:

- `lang` — `EN` (default) or `TC`. Affects alert `message` language. Live captures accepted lowercase `isl`/`cen` as well.

The pair must be a real line-station combination. Interchanges are **not** one request: Admiralty is four calls (`EAL`, `ISL`, `TWL`, `SIL`).

### Lines in v1.7

| Code | Line | UP destinations | DOWN destinations |
| --- | --- | --- | --- |
| AEL | Airport Express | AIR, AWE | HOK |
| TCL | Tung Chung Line | TUC | HOK |
| TML | Tuen Ma Line | TUM | WKS |
| TKL | Tseung Kwan O Line | POA, LHP | TIK, NOP |
| EAL | East Rail Line | LMC, LOW, SHS, TAP, RAC, FOT, SHT | ADM, HUH, MKK |
| SIL | South Island Line | SOH | ADM |
| TWL | Tsuen Wan Line | TSW | CEN |
| ISL | Island Line | CHW | KET |
| KTL | Kwun Tong Line | TIK | WHA |
| DRL | Disneyland Resort Line | SUN | DIS |

Station codes for each line live in [`mtr_schedule/stations.json`](../mtr_schedule/stations.json) (from the official CSV, plus Racecourse `RAC` from the API spec).

### Not covered by this API

- Light Rail (use `/mtr/lrt/getSchedule`)
- High Speed Rail / West Kowloon
- MTR Bus, MTR Feeder Bus
- Intercity through trains
- Tung Chung East / Tung Chung West (not in the 2026-08-15 station CSV)

Merged historical names: West Rail and Ma On Shan Line are Tuen Ma Line (`TML`).

## Success payload

HTTP `200` with:

```json
{
  "sys_time": "2026-08-16 01:48:32",
  "curr_time": "2026-08-16 01:48:26",
  "data": {
    "TWL-ADM": {
      "curr_time": "2026-08-16 01:48:26",
      "sys_time": "2026-08-16 01:48:32",
      "UP": [ { "seq": "1", "dest": "TSW", "plat": "1", "time": "2026-08-16 06:07:26", "ttnt": "258", "valid": "Y", "source": "+" } ],
      "DOWN": [ { "seq": "1", "dest": "CEN", "plat": "4", "time": "2026-08-16 06:07:54", "ttnt": "259", "valid": "Y", "source": "+" } ]
    }
  },
  "isdelay": "N",
  "status": 1,
  "message": "successful"
}
```

Train objects:

| Field | Official dictionary | Live behaviour |
| --- | --- | --- |
| `seq` | 1–4 | string `"1"`…`"4"` |
| `dest` | 3-letter station | matches UP/DOWN table |
| `plat` | platform number | string; Airport can be `1/3` |
| `time` | `yyyy-MM-dd HH:mm:ss` | Hong Kong local, no offset |
| `ttnt` | Dummy N/A | **minutes to train** (string) |
| `valid` | Dummy N/A | `"Y"` |
| `source` | Dummy N/A | `"+"` or `"-"` |
| `timeType` | `timetype` (EAL) | live camelCase `timeType`: `A` / `D` |
| `route` | EAL via Racecourse | `""` or `"RAC"` |

Terminus stations often omit one direction (Whampoa `KTL-WHA` had only `UP`; Admiralty `SIL-ADM` had only `UP`).

## How to read “the next train”

1. Confirm `status == 1` and you are not in a data-absence payload (`isdelay == "Y"` with `"-"` timestamps).
2. Read `data["{LINE}-{STA}"]`.
3. For each of `UP` / `DOWN` that exists, the next train is the item with `seq == "1"` (or the smallest numeric `ttnt`).
4. Empty arrays with `status: 1` and `isdelay: "N"` mean no upcoming trains are published (typical after the last train and before the first train of the next day). That is different from documented data absence.

Overnight capture on 2026-08-16 ~01:49 HKT:

- `TWL-ADM`, `ISL-CEN`, `EAL-HUH`, `AEL-AIR`, `KTL-WHA`, `SIL-ADM`, `TML-HUH` already listed the first trains of the morning (`ttnt` in the 200–280 minute range).
- `TKL-TKO` and `DRL-SUN` returned empty direction arrays.

## Alerts and errors

HTTP status is still 200. Look at JSON `status`.

Documented:

- Special arrangement: `status: 0`, human `message`, `url`, and `cur_time` (not `curr_time`).
- Station suspension: `status: 0`, `message` such as `"LOW station is suspended"`.
- Data absence: `status: 1`, `isdelay: "Y"`, timestamps `"-"`.
- HTTP `429` / `500` are defined; not observed here. No published numeric rate limit. Dataset refresh is every 10 seconds, matching `Cache-Control: max-age=10`.

Observed application errors (not listed in the PDF):

| `error.errorCode` | When |
| --- | --- |
| `NT-301` | missing `line` / `sta` |
| `NT-205` | unknown / disabled line (`XXX line is disabled in CMS.`) |
| `NT-204` | invalid pair, or Racecourse with no service (`The contents are empty!`) |

`EAL-RAC` returned `NT-204` on a non-race Saturday. The station is in the API spec but not in the static lines-and-stations CSV.

## Transport behaviour (live headers)

- `content-type: application/json; charset=utf-8`
- `access-control-allow-origin: *` (browser clients work)
- `cache-control: public, must-revalidate, max-age=10`
- Served via CloudFront in front of an Azure origin

## Light Rail

Different path and identifier:

```text
https://rt.data.gov.hk/v1/transport/mtr/lrt/getSchedule?station_id=600&with_special=1
```

`with_special=1` includes special routes (`special: 1` plus remark fields). The unofficial `/mtr/lrnt/getSchedule` path returns HTTP 404.

Catalogue: https://opendata.mtr.com.hk/data/light_rail_routes_and_stops.csv

Overnight, station `600` returned `status: 2` with `end_service_status: 1` per platform and no `route_list`.

## Related open-data files

- Fares and barrier-free facilities: https://data.gov.hk/en-data/dataset/mtr-data-routes-fares-barrier-free-facilities
- Community TypeScript client: [`mtr-kit`](https://github.com/MTR-Today/mtr-kit) (`stopScheduleApi.get({ line, stop })` → this same URL)

## Capturing from this repo

```bash
python3 -m mtr_schedule TWL ADM
python3 -m mtr_schedule ADM          # every line at an interchange
python3 -m mtr_schedule TKL TKO --json
```
