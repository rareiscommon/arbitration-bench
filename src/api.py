"""FastAPI service exposing the arbitration-bench endpoints (SPEC §17)."""

import uuid
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

import src.graph as graph_mod
import src.providers as providers_mod
from src.config import load_adjudicator, load_panel
from src.routing import route_and_arbitrate
from src.schemas import FinalVerdict
from src.storage import VerdictStore


class ArbitrateRequest(BaseModel):
    """Single-sample arbitration request payload."""

    prompt: str = Field(..., min_length=1)
    candidate_output: str = Field(..., min_length=1)
    config: str = "configs/heterogeneous.yaml"
    routing: Literal["full", "gated"] = "full"
    seed: int = 42


class ArbitrateResponse(BaseModel):
    """Single-sample arbitration response reusing FinalVerdict."""

    verdict_id: str
    verdict: FinalVerdict
    trace_id: str


class BatchItem(BaseModel):
    """Single item in a batch arbitration request."""

    prompt: str = Field(..., min_length=1)
    candidate_output: str = Field(..., min_length=1)


class BatchArbitrateRequest(BaseModel):
    """Batch arbitration request payload."""

    items: list[BatchItem] = Field(..., min_length=1)
    config: str = "configs/heterogeneous.yaml"
    seed: int = 42


class BatchArbitrateResponse(BaseModel):
    """Batch job acknowledgement."""

    job_id: str
    status: Literal["queued"] = "queued"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize VerdictStore on app startup."""
    if not hasattr(app.state, "store") or app.state.store is None:
        app.state.store = VerdictStore("results/verdicts.db", "results/traces")
    yield


app = FastAPI(title="arbitration-bench", version="0.1.0", lifespan=lifespan)


def _get_store(request: Request) -> VerdictStore:
    store = getattr(request.app.state, "store", None)
    if store is None:
        store = VerdictStore("results/verdicts.db", "results/traces")
        request.app.state.store = store
    return store


async def _run_batch_job(
    job_id: str,
    req: BatchArbitrateRequest,
    store: VerdictStore,
) -> None:
    panel = load_panel(req.config)
    adj = load_adjudicator(panel["adjudicator_config"])
    provider = providers_mod.get_provider()

    for idx, item in enumerate(req.items):
        state = await graph_mod.run_arbitration(
            prompt=item.prompt,
            candidate_output=item.candidate_output,
            panel_config=panel,
            adj_config=adj,
            seed=req.seed,
            provider=provider,
        )
        verdict = state["verdict"]
        if verdict is not None:
            store.save_verdict(
                run_id=job_id,
                panel_config_name=panel["name"],
                sample_id=f"{job_id}-{idx}",
                prompt=item.prompt,
                candidate_output=item.candidate_output,
                verdict=verdict,
                critic_reports=state.get("critic_reports", []),
                critic_failures=state.get("critic_failures", []),
                disagreements=state.get("disagreements", []),
                routing_path=state.get("routing_path", "adjudicate"),
                metadata={"seed": req.seed, "config_path": req.config},
            )


@app.get("/v1/health")
async def health() -> dict:
    """Liveness and provider reachability summary."""
    return {"status": "ok", "providers": {"default": "litellm"}}


@app.post("/v1/arbitrate", response_model=ArbitrateResponse)
async def arbitrate(req: ArbitrateRequest, request: Request) -> ArbitrateResponse:
    """Run full arbitration over a single prompt/candidate pair."""
    panel = load_panel(req.config)
    adj_path = panel["adjudicator_config"]
    provider = providers_mod.get_provider()
    store = _get_store(request)

    if req.routing == "gated":
        routed = await route_and_arbitrate(
            prompt=req.prompt,
            candidate_output=req.candidate_output,
            panel_config_path=req.config,
            adj_config_path=adj_path,
            provider=provider,
            store=store,
            seed=req.seed,
            threshold=float(panel.get("confidence_threshold", 0.85)),
        )
        return ArbitrateResponse(
            verdict_id=routed["verdict_id"],
            verdict=routed["verdict"],
            trace_id=routed["trace_id"],
        )

    adj = load_adjudicator(adj_path)

    state = await graph_mod.run_arbitration(
        prompt=req.prompt,
        candidate_output=req.candidate_output,
        panel_config=panel,
        adj_config=adj,
        seed=req.seed,
        provider=provider,
    )
    verdict = state["verdict"]
    if verdict is None:
        raise HTTPException(status_code=500, detail="Arbitration failed to produce a verdict")

    run_id = f"api-{uuid.uuid4().hex[:12]}"
    verdict_id = store.save_verdict(
        run_id=run_id,
        panel_config_name=panel["name"],
        sample_id=None,
        prompt=req.prompt,
        candidate_output=req.candidate_output,
        verdict=verdict,
        critic_reports=state.get("critic_reports", []),
        critic_failures=state.get("critic_failures", []),
        disagreements=state.get("disagreements", []),
        routing_path=state.get("routing_path", "adjudicate"),
        metadata={"seed": req.seed, "config_path": req.config},
    )

    return ArbitrateResponse(verdict_id=verdict_id, verdict=verdict, trace_id=run_id)


@app.post("/v1/arbitrate/batch", response_model=BatchArbitrateResponse)
async def arbitrate_batch(
    req: BatchArbitrateRequest,
    background_tasks: BackgroundTasks,
    request: Request,
) -> BatchArbitrateResponse:
    """Queue an in-process background batch arbitration job."""
    job_id = f"batch-{uuid.uuid4().hex[:12]}"
    store = _get_store(request)
    background_tasks.add_task(_run_batch_job, job_id, req, store)
    return BatchArbitrateResponse(job_id=job_id, status="queued")


@app.get("/v1/arbitrations/{verdict_id}")
async def get_arbitration(verdict_id: str, request: Request) -> dict:
    """Return a stored verdict with full critic audit trail."""
    store = _get_store(request)
    record = store.get_verdict(verdict_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Verdict not found")
    return record


@app.get("/v1/analytics")
async def analytics(request: Request) -> dict:
    """Return aggregate analytics across all stored verdicts."""
    store = _get_store(request)
    return store.get_analytics()
