import asyncio
import json
import httpx
from config import settings

async def main():
    auth_id = settings.vobiz_auth_id
    auth_token = settings.vobiz_auth_token
    app_id = getattr(settings, "vobiz_application_id", "83503256730422106") or "83503256730422106"
    headers = {"X-Auth-ID": auth_id, "X-Auth-Token": auth_token}
    async with httpx.AsyncClient() as client:
        r = await client.get(
            f"https://api.vobiz.ai/api/v1/Account/{auth_id}/Application/{app_id}/",
            headers=headers
        )
        print("Status:", r.status_code)
        try:
            print(json.dumps(r.json(), indent=2))
        except Exception:
            print(r.text)

if __name__ == "__main__":
    asyncio.run(main())
