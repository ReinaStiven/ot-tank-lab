import asyncio
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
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


def create_app(plant: PlantState | None = None) -> FastAPI:
    plant = plant or PlantState()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        physics_task = asyncio.create_task(run_physics(plant))
        try:
            yield
        finally:
            physics_task.cancel()
            with suppress(asyncio.CancelledError):
                await physics_task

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
            "events": list(reversed(plant.events[-12:])),
        }

    @application.post("/api/operator-intent")
    async def set_operator_intent(request: OperatorIntentRequest) -> dict[str, float]:
        plant.operator_target = request.value
        return {"operator_target": plant.operator_target}

    @application.post("/api/setpoint")
    async def write_setpoint(request: SetpointRequest) -> dict[str, float | str]:
        plant.setpoint = request.value
        plant.last_actor = request.actor
        plant.events.append(
            {
                "time": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
                "value": request.value,
                "actor": request.actor,
            }
        )
        del plant.events[:-24]
        return {"setpoint": plant.setpoint, "actor": plant.last_actor}

    return application


app = create_app()