# Compliance Inspection API

A small REST API for recording and tracking regulated equipment inspections.

**Documentation:** https://kneekoco.github.io/my-docs-site/docs/compliance-inspection-api/quickstart

## Why this exists

This API was built as the subject of a documentation project. Rather than writing reference docs against someone else's service, I built a small API so the documentation could be verified against real behavior — every status code, constraint, and edge case described in the docs was tested against this code.

The domain comes from regulated rail maintenance, where I spent several years building inspection and qualification tracking systems. Inspections are opened, performed, and closed, and the record has to survive an audit.

## Design notes

A few decisions worth explaining, since they shape the API surface:

- **Records cannot be created in a terminal state.** A new inspection is always `pending`. Recording an outcome requires a second call to `PATCH`. This costs a round trip but produces an auditable trail of when the inspection was opened and when it was resolved — which is the point in a regulated context.
- **`inspection_type` is unvalidated free text.** Deliberate, but it pushes consistency onto the caller. A production version would validate against a controlled vocabulary.
- **`PATCH` preserves `notes` when the field is omitted.** Omission means "leave unchanged," not "clear."
- **Storage is in-memory.** This is a documentation subject, not a production service. Restarting clears all records.

## Requirements

- Python 3.9 or newer

## Running it

```bash
python -m venv venv
source venv/bin/activate        # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

The API runs at `http://127.0.0.1:8000`.

- Interactive docs (Swagger UI): `http://127.0.0.1:8000/docs`
- OpenAPI spec: `http://127.0.0.1:8000/openapi.json`

## Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/v1/inspections` | Create an inspection record |
| `GET` | `/v1/inspections` | List inspections, with status filter and pagination |
| `GET` | `/v1/inspections/{id}` | Retrieve a single inspection |
| `PATCH` | `/v1/inspections/{id}` | Update status and notes |

All endpoints require a bearer token. See the [Authentication guide](https://kneekoco.github.io/my-docs-site/docs/compliance-inspection-api/authentication).

## Example

```bash
curl -X POST http://127.0.0.1:8000/v1/inspections \
  -H "Authorization: Bearer demo-token-replace-me" \
  -H "Content-Type: application/json" \
  -d '{
    "asset_id": "MP36PH-3C-08",
    "inspection_type": "cab_signal_92_day",
    "inspector": "N. Sorensen"
  }'
```

## Security

The API token is hardcoded in `main.py` as `demo-token-replace-me`. This is fine for local use and for reading the documentation. Do not deploy this as-is — move the token to an environment variable and rotate it first.

## License

MIT
