import asyncio

from sqlalchemy import text

from app.database.connection import engine


async def check_database_connection():

    try:
        async with engine.connect() as connection:

            result = await connection.execute(
                text("SELECT 1")
            )

            print("Database connection successful!")

            print(f"Database response: {result.scalar_one()}")

    except Exception as error:

        print("Database connection failed!")
        print(f"Error: {type(error).__name__}: {error}")

        raise

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(check_database_connection())