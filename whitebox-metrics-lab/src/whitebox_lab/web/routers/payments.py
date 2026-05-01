"""Payment routing HTTP edge."""

from __future__ import annotations

from fastapi import APIRouter, Request

from whitebox_lab.schemas.payment import PaymentRouteRequest, PaymentRouteResponse

from whitebox_lab.services.payment_orchestration import PaymentOrchestrationService

router = APIRouter()


@router.post("/v1/payments/route", response_model=PaymentRouteResponse)
def route_payments(payload: PaymentRouteRequest, request: Request) -> PaymentRouteResponse:
    svc = PaymentOrchestrationService(redis_conn=request.app.state.redis, settings=request.app.state.settings)

    return svc.execute(payload)
