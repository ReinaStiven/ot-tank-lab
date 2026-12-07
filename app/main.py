import asyncio
import os
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


@dataclass
class PlantState:
    level: float = 50.0
    setpoint: float = 50.0
    operator_target: float = 50.0
    last_actor: str = "simulador"
    events: list[dict[str, str | float]] = field(default_factory=list)


class SetpointRequest(BaseModel):
    value: float = Field(ge=0, le=100)
    actor: str = Field(min_length=1, max_length=24)


class OperatorIntentRequest(BaseModel):
    value: float = Field(ge=0, le=100)


async def run_physics(plant: PlantState) -> None:
    while True:
        difference = plant.setpoint - plant.level
        plant.level += max(-1.0, min(1.0, difference))
        await asyncio.sleep(0.5)


def record_event(plant: PlantState, value: float, actor: str) -> None:
    plant.events.append(
        {
            "time": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
            "value": value,
            "actor": actor,
        }
    )
    del plant.events[:-24]


async def run_public_operator(plant: PlantState) -> None:
    targets = (50.0, 70.0)
    turn = 0
    while True:
        target = targets[turn % len(targets)]
        plant.operator_target = target
        record_event(plant, target, "operador")
        turn += 1
        await asyncio.sleep(15)


async def run_public_attacker(plant: PlantState) -> None:
    while True:
        plant.setpoint = 95.0
        plant.last_actor = "bot atacante"
        record_event(plant, 95.0, "bot atacante")
        await asyncio.sleep(3)


def create_app(
    plant: PlantState | None = None,
    *,
    public_read_only: bool | None = None,
    public_demo: bool | None = None,
) -> FastAPI:
    plant = plant or PlantState()
    if public_read_only is None:
        public_read_only = os.getenv("PUBLIC_READ_ONLY", "").lower() in {"1", "true", "yes"}
    if public_demo is None:
        public_demo = os.getenv("PUBLIC_DEMO", "").lower() in {"1", "true", "yes"}
    if public_demo and not public_read_only:
        raise ValueError("The public simulation requires read-only mode.")
    if public_demo:
        plant.setpoint = 95.0
        plant.last_actor = "bot atacante"
        record_event(plant, 95.0, "bot atacante")

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        tasks = [asyncio.create_task(run_physics(plant))]
        if public_demo:
            tasks.extend(
                [
                    asyncio.create_task(run_public_operator(plant)),
                    asyncio.create_task(run_public_attacker(plant)),
                ]
            )
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    application = FastAPI(title="OT Tank Lab", lifespan=lifespan)
    static_dir = Path(__file__).parent / "static"
    application.mount("/static", StaticFiles(directory=static_dir), name="static")

    @application.get("/")
    async def scada() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @application.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/api/state")
    async def state() -> dict[str, object]:
        return {
            "level": round(plant.level, 1),
            "setpoint": round(plant.setpoint, 1),
            "operator_target": round(plant.operator_target, 1),
            "last_actor": plant.last_actor,
            "compromised": abs(plant.setpoint - plant.operator_target) > 2,
            "public_read_only": public_read_only,
            "events": list(reversed(plant.events[-12:])),
        }

    @application.post("/api/operator-intent")
    async def set_operator_intent(request: OperatorIntentRequest) -> dict[str, float]:
        if public_read_only:
            raise HTTPException(status_code=403, detail="Public demo is read-only.")
        plant.operator_target = request.value
        return {"operator_target": plant.operator_target}

    @application.post("/api/setpoint")
    async def write_setpoint(request: SetpointRequest) -> dict[str, float | str]:
        if public_read_only:
            raise HTTPException(status_code=403, detail="Public demo is read-only.")
        plant.setpoint = request.value
        plant.last_actor = request.actor
        record_event(plant, request.value, request.actor)
        return {"setpoint": plant.setpoint, "actor": plant.last_actor}

    return application


app = create_app()