import asyncio

import httpx


LOCAL_API = "http://127.0.0.1:8000"
TARGETS = (50.0, 70.0)


async def operate() -> None:
    turn = 0
    async with httpx.AsyncClient(timeout=2.0) as client:
        print("Operador activo: alterna entre 50% y 70% cada 15 segundos.")
        while True:
            target = TARGETS[turn % len(TARGETS)]
            try:
                await client.post(f"{LOCAL_API}/api/operator-intent", json={"value": target})
                response = await client.post(
                    f"{LOCAL_API}/api/setpoint",
                    json={"value": target, "actor": "operador"},
                )
                response.raise_for_status()
                print(f"Referencia legítima: {target:.0f}%")
            except httpx.HTTPError as error:
                print(f"No se pudo contactar el simulador local: {error}")
            turn += 1
            await asyncio.sleep(15)


if __name__ == "__main__":
    asyncio.run(operate())