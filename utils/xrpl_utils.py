import asyncio
from xrpl.asyncio.clients import AsyncJsonRpcClient
from xrpl.models.requests import AccountLines
from xrpl.core.addresscodec import is_valid_classic_address

XRPL_RPC = "https://xrplcluster.com"
VULTUS_ISSUER = "rN6yfVAaZpzSG1RK5A38HxZGRya3JvKY6N"
VULTUS_CURRENCY = "56554C5455530000000000000000000000000000"

async def get_vultus_balance(wallet: str) -> float:
    if not is_valid_classic_address(wallet):
        print(f"[ERROR] Invalid XRPL address: {wallet}")
        return 0.0

    try:
        client = AsyncJsonRpcClient(XRPL_RPC)

        async def fetch_lines():
            req = AccountLines(account=wallet)
            return await client.request(req)

        response = await asyncio.wait_for(fetch_lines(), timeout=10.0)

        lines = response.result.get("lines", [])
        print(f"[DEBUG] Trust lines for {wallet}:")
        for line in lines:
            print(f"  - Currency: {line['currency']}, Issuer: {line['account']}, Balance: {line['balance']}")
            if line["currency"] == VULTUS_CURRENCY and line["account"] == VULTUS_ISSUER:
                print("[MATCH] Found VULTUS trust line")
                return float(line["balance"])

        print("[INFO] No matching VULTUS trust line found.")
        return 0.0

    except asyncio.TimeoutError:
        print(f"[ERROR] XRPL request timed out for {wallet}")
        return -1.0
    except Exception as e:
        print(f"[ERROR] XRPL check failed: {e}")
        return -1.0
