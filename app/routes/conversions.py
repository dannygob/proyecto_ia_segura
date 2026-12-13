import asyncio

from fastapi import APIRouter, HTTPException, status

from app.services.conversions import (
    UNIT_CATALOG,
    ConversionError,
    CurrencyRateError,
    get_currency_rates,
)


router = APIRouter(prefix="/api/conversions", tags=["conversions"])


@router.get("/units")
def list_units() -> dict:
    return {"dimensions": UNIT_CATALOG}


@router.get("/currencies/{base}")
async def list_currency_rates(base: str) -> dict:
    try:
        return await asyncio.to_thread(get_currency_rates, base)
    except ConversionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except CurrencyRateError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
