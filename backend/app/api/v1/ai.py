from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.llm_client import invoke_llm_json

router = APIRouter(prefix="/ai", tags=["ai"])


class CircularParseIn(BaseModel):
    framework_name: str = Field(min_length=1, max_length=200)
    clause_number: str = Field(min_length=1, max_length=64)
    requirement_text: str = Field(min_length=1, max_length=8000)


class RefineMapIn(BaseModel):
    observation_title: str = Field(min_length=1, max_length=240)
    raw_action_plan: str = Field(min_length=1, max_length=4000)


@router.post("/draft-crcic")
async def draft_crcic_via_llm(
    payload: CircularParseIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Calls configured LLM_BASE_URL. Returns HTTP 503 if unreachable — never mock AI."""
    result = await invoke_llm_json(
        system_prompt="You are a banking RBIA specialist. Emit strict JSON with keys: cause, risk, control, indent, checklist.",
        user_prompt=f"Framework: {payload.framework_name}\nClause: {payload.clause_number}\nRequirement: {payload.requirement_text}",
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ING",
        action_type="AI_ACTION",
        new_value_json={"clause_number": payload.clause_number},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"draft_only": True, "crcic": result}


@router.post("/refine-map")
async def refine_map_via_llm(
    payload: RefineMapIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Calls configured LLM_BASE_URL. Returns HTTP 503 if unreachable — never mock AI."""
    result = await invoke_llm_json(
        system_prompt="Polish the auditee action plan into a SMART plan in JSON with key smart_map. Do not invent facts.",
        user_prompt=f"Observation: {payload.observation_title}\nDraft MAP: {payload.raw_action_plan}",
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ACT",
        action_type="AI_ACTION",
        new_value_json={"observation_title": payload.observation_title},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return result
