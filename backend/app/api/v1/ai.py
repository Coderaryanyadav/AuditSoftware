from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.database import get_db
from app.core.llm_client import invoke_llm_json
from app.models.foundation import AuditLog
from app.core.ids import generate_display_id
from app.core.time_utils import utc_now

router = APIRouter(prefix="/ai", tags=["ai"])


class CircularParseIn(BaseModel):
    framework_name: str
    clause_number: str
    requirement_text: str


class RefineMapIn(BaseModel):
    observation_title: str
    raw_action_plan: str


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
    ts = utc_now()
    log_id = await generate_display_id(session, "LOG", year=ts.year)
    session.add(
        AuditLog(
            display_id=log_id,
            timestamp_utc=ts,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="ING",
            action_type="AI_ACTION",
            new_value_json={"clause_number": payload.clause_number},
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
    )
    await session.commit()
    return {"draft_only": True, "crcic": result}


@router.post("/refine-map")
async def refine_map_via_llm(
    payload: RefineMapIn,
    principal: Principal = Depends(require_audit_function),
):
    """Calls configured LLM_BASE_URL. Returns HTTP 503 if unreachable — never mock AI."""
    return await invoke_llm_json(
        system_prompt="Polish the auditee action plan into a SMART plan in JSON with key smart_map. Do not invent facts.",
        user_prompt=f"Observation: {payload.observation_title}\nDraft MAP: {payload.raw_action_plan}",
    )
