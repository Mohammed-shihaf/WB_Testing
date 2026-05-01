# Generated JSON Schemas (`catalog.json` + `*.schema.json`)

Materialise artifacts for contract tests / API portals:

```powershell
whitebox-export-schemas
# or:
python -m whitebox_lab.tools.export_json_schemas
```

Outputs land in `schemas/json/` relative to `WB_SCHEMA_EXPORT_BASE` (`.` by default).
