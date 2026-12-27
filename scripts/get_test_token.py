import asyncio
from getpass import getpass

from httpx import AsyncClient as HTTPXAsyncClient

from app.config import settings
from supabase import AsyncClientOptions, acreate_client


async def main():

    async with HTTPXAsyncClient() as httpx_client:

        options = AsyncClientOptions(
            httpx_client=httpx_client
        )

        supabase = await acreate_client(
            settings.supabase_url,
            settings.supabase_publishable_key.get_secret_value(),
            options=options,
        )

        email = input("Enter your email: ").strip()
        password = getpass("Enter your password: ")

        response = await supabase.auth.sign_in_with_password(
            {
                "email": email,
                "password": password,
            }
        )

        if response.session is None:
            raise RuntimeError("Login succeeded without an access token")

        print("\nLogin successful!")
        print("\nYour access token:")
        print(response.session.access_token)


if __name__ == "__main__":
    asyncio.run(main())