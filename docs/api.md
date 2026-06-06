# API

The API is a small FastAPI skeleton for data access and future model prediction.

Run it from the project root:

```bash
python scripts/run_api.py
```

## Endpoints

### `GET /health`

Returns API status and current model status.

```json
{
  "status": "ok",
  "model_status": "not_trained"
}
```

### `GET /metadata`

Returns processed dataset availability, row counts, date range, feature columns,
and label columns.

### `GET /grid`

Query parameters:

- `limit`: maximum rows, default `500`
- `offset`: pagination offset, default `0`

Returns unique grid cells from `data/processed/final_3day.csv`.

### `GET /features`

Query parameters:

- `split`: `all`, `train`, or `test`
- `period_start`: optional `YYYY-MM-DD`
- `limit`: maximum rows, default `500`
- `offset`: pagination offset, default `0`

Returns processed feature and label rows.

### `POST /predict`

Validates a list of feature rows, but no model is trained yet. The response is:

```json
{
  "model_status": "not_trained",
  "message": "No model artifact is available yet.",
  "rows_received": 1,
  "predictions": []
}
```

The prediction contract is intentionally stable so a trained model can be plugged
in later without changing frontend or client code.
