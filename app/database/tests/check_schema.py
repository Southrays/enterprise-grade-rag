import asyncio

from sqlalchemy import func, select

from app.database.connection import AsyncSessionLocal, engine
from app.database.models import Profile, UsageRecord


async def check_tables():

    try:
        async with AsyncSessionLocal() as session:

            profiles_result = await session.execute(
                select(func.count()).select_from(Profile)
            )

            usage_result = await session.execute(
                select(func.count()).select_from(UsageRecord)
            )

            profiles_count = profiles_result.scalar_one()
            usage_count = usage_result.scalar_one()

            print("Database tables successfully accessed!")

            print(f"Registered profiles: {profiles_count}")
            print(f"Usage records: {usage_count}")

    except Exception as error:

        print(f"Database query failed: {error}")
        raise

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(check_tables())