"""
n8n Workflow Automation Endpoints.

n8n handles the execution layer — when AI agents recommend actions,
n8n carries them out by calling ad platform APIs (Google Ads, Meta, Klaviyo).
"""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional
from backend.app.services import n8n_service
from backend.app.agents.activity_bus import activity_bus

router = APIRouter(prefix="/api/n8n", tags=["n8n Workflow Automation"])


class WorkflowTrigger(BaseModel):
    action_type: str = Field(..., description="pause_campaign, adjust_budget, send_alert, execute_recommendation")
    campaign_name: str = Field(..., description="Campaign or action name")
    platform: str = Field(..., description="google, meta, email, affiliate")
    details: dict = Field(default={})


class WorkflowResult(BaseModel):
    workflow_id: str
    status: str
    action_taken: str
    details: dict = Field(default={})


@router.get(
    "/status",
    summary="n8n connection status & workflows",
    description="Checks n8n health, lists all workflows and their active state.",
)
async def check_status():
    return await n8n_service.get_status()


@router.post(
    "/trigger",
    summary="Trigger n8n workflow",
    description="""
Sends a campaign action to n8n for execution. n8n calls the appropriate
ad platform API (Google Ads, Meta, Klaviyo, etc).

**Action types:** pause_campaign, adjust_budget, send_alert, execute_recommendation
    """,
)
async def trigger_workflow(body: WorkflowTrigger):
    return await n8n_service.trigger_webhook(
        body.action_type, body.campaign_name, body.platform, body.details
    )


@router.post(
    "/webhook/result",
    summary="Receive workflow result from n8n",
    description="Called by n8n after execution. Logs the result to the activity feed.",
)
async def receive_result(body: WorkflowResult):
    await activity_bus.publish({
        "type": "response_complete", "agent": "n8n",
        "detail": f"Workflow {body.workflow_id}: {body.action_taken}",
    })
    return {"received": True}


@router.post(
    "/activate-all",
    summary="Activate all n8n workflows",
    description="Uses the n8n API key to activate all workflows programmatically.",
)
async def activate_all():
    return await n8n_service.ensure_workflows_active()
