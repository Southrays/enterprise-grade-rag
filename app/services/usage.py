from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import UsageRecord


async def record_usage(
    db: AsyncSession,
    user_id: UUID,
    model_name: str,
    token_usage: dict[str, int],
) -> None:
    usage_record = UsageRecord(
        user_id=user_id,
        model_name=model_name,
        input_tokens=token_usage["input_tokens"],
        output_tokens=token_usage["output_tokens"],
        total_tokens=token_usage["total_tokens"],
    )

    db.add(usage_record)
    await db.commit()



async def get_monthly_token_usage(
    db: AsyncSession,
    user_id: UUID,
) -> int:
    now = datetime.now(UTC)

    # Beginning of the current calendar month.
    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    # Beginning of the next calendar month.
    if month_start.month == 12:
        next_month = month_start.replace(
            year=month_start.year + 1,
            month=1,
        )
    else:
        next_month = month_start.replace(
            month=month_start.month + 1,
        )

    query = select(
        func.coalesce(func.sum(UsageRecord.total_tokens), 0)
    ).where(
        UsageRecord.user_id == user_id,
        UsageRecord.created_at >= month_start,
        UsageRecord.created_at < next_month,
    )

    result = await db.execute(query)

    return int(result.scalar_one())


async def check_monthly_token_limit(
    db: AsyncSession,
    user_id: UUID,
    monthly_token_limit: int,
) -> int:
    monthly_usage = await get_monthly_token_usage(
        db=db,
        user_id=user_id,
    )

    if monthly_usage >= monthly_token_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "message": "Monthly token limit reached.",
                "monthly_usage": monthly_usage,
                "monthly_token_limit": monthly_token_limit,
                "remaining_tokens": 0,
            },
        )

    return monthly_usage



async def get_usage_summary(
    db: AsyncSession,
    user_id: UUID,
    monthly_token_limit: int,
) -> dict[str, int | float]:

    monthly_usage = await get_monthly_token_usage(
        db=db,
        user_id=user_id,
    )

    remaining_tokens = max(
        0,
        monthly_token_limit - monthly_usage,
    )

    usage_percentage = (
        100.0
        if monthly_token_limit == 0
        else round(
            (monthly_usage / monthly_token_limit) * 100,
            2,
        )
    )

    return {
        "monthly_token_limit": monthly_token_limit,
        "monthly_tokens_used": monthly_usage,
        "remaining_tokens": remaining_tokens,
        "usage_percentage": usage_percentage,
    }