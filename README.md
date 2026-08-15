# mtr-schedule

Capture the next Hong Kong MTR train from the public [DATA.GOV.HK Next Train API](https://data.gov.hk/en-data/dataset/mtr-data2-nexttrain-data).

MTR does not publish an OpenAPI file. This repo reconstructs the contract from the official v1.7 PDF spec plus live responses.

- Investigation: [`docs/mtr-next-train-api.md`](docs/mtr-next-train-api.md)
- OpenAPI 3.1: [`openapi/mtr-next-train.yaml`](openapi/mtr-next-train.yaml)
- Station catalogue: [`mtr_schedule/stations.json`](mtr_schedule/stations.json)

Data © MTR Corporation Limited, used under the [DATA.GOV.HK terms](https://data.gov.hk/en/terms-and-conditions).

## Next train

```bash
python3 -m mtr_schedule TWL ADM
python3 -m mtr_schedule ADM
python3 -m mtr_schedule TKL TKO --json
```

`LINE STA` queries one platform set. A station code alone queries every heavy-rail line at that interchange.

The API:

```text
GET https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php?line=TWL&sta=ADM
```

No key. `data["TWL-ADM"].UP[0]` / `.DOWN[0]` are the next trains (`ttnt` = minutes).

## Tests

```bash
python3 -m unittest discover -s tests -v
```
