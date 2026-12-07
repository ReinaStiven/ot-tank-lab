import asyncio

import httpx


LOCAL_API = "http://127.0.0.1:8000"


async def simulate_unauthorized_write() -> None:
    async with httpx.AsyncClient(timeout=2.0) as client:
        print("Misión 1: bot de demostración limitado al simulador en 127.0.0.1.")
        while True:
            try:
                response = await client.post(
                    f"{LOCAL_API}/api/setpoint",
                    json={"value": 95, "actor": "bot atacante"},
                )
                response.raise_for_status()
                print("Escritura de demostración aceptada: setpoint 95%.")
            except httpx.HTTPError as error:
                print(f"Escritura rechazada o simulador no disponible: {error}")
            await asyncio.sleep(3)


if __name__ == "__main__":
    asyncio.run(simulate_unauthorized_write())