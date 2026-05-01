"""Inventory adjustment HTTP adapter."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from whitebox_lab.schemas.inventory import InventoryAdjustRequest, InventoryAdjustResponse

from whitebox_lab.services.inventory_command import InventoryCommandService

router = APIRouter()


@router.post("/v1/inventory/adjustments", response_model=InventoryAdjustResponse)
def inventory_adjust(payload: InventoryAdjustRequest, request: Request) -> InventoryAdjustResponse:
    svc = InventoryCommandService(redis_conn=request.app.state.redis, settings=request.app.state.settings)

    outcome = svc.execute(payload)

    if outcome is None:

        raise HTTPException(status_code=422, detail={"code": "invalid_inventory_move"})

    return outcome
