"""JSON Schema catalog generation."""

from __future__ import annotations

import json

from pathlib import Path

from typing import Any


from whitebox_lab.schemas.inventory import InventoryAdjustRequest, InventoryAdjustResponse

from whitebox_lab.schemas.payment import PaymentRouteRequest, PaymentRouteResponse


def discover_models() -> dict[str, type[Any]]:

    return {
        "payment_route_request": PaymentRouteRequest,
        "payment_route_response": PaymentRouteResponse,
        "inventory_adjust_request": InventoryAdjustRequest,
        "inventory_adjust_response": InventoryAdjustResponse,
    }


def export_schemas(destination_dir: Path) -> list[Path]:

    destination_dir.mkdir(parents=True, exist_ok=True)

    outputs: list[Path] = []

    catalog: dict[str, Any] = {"$schema": "https://json-schema.org/draft/2020-12/schema", "exports": {}}

    for slug, model in discover_models().items():

        blob = model.model_json_schema()

        target = destination_dir / f"{slug}.schema.json"

        target.write_text(json.dumps(blob, indent=2), encoding="utf-8")

        outputs.append(target)

        catalog["exports"][slug] = {"$ref": f"./{slug}.schema.json"}

    catalog_path = destination_dir / "catalog.json"

    catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")

    outputs.append(catalog_path)

    return outputs
