"""
n8n Workflow Integration Service.

Manages n8n workflows and triggers them from the app.
Uses the n8n Public API with API key authentication.
"""
import httpx
from backend.app.config import settings
from backend.app.agents.activity_bus import activity_bus


def _headers():
    return {"X-N8N-API-KEY": settings.N8N_API_KEY} if settings.N8N_API_KEY else {}


async def get_status() -> dict:
    """Check n8n connection and list active workflows."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            health = await client.get(f"{settings.N8N_BASE_URL}/healthz")
            wf_resp = await client.get(
                f"{settings.N8N_BASE_URL}/api/v1/workflows",
                headers=_headers(),
            )
            workflows = []
            if wf_resp.status_code == 200:
                for w in wf_resp.json().get("data", []):
                    workflows.append({
                        "id": w["id"],
                        "name": w["name"],
                        "active": w.get("active", False),
                    })
            return {
                "connected": True,
                "url": settings.N8N_BASE_URL,
                "health": "ok" if health.status_code == 200 else "unhealthy",
                "workflows": workflows,
            }
    except Exception as e:
        return {"connected": False, "url": settings.N8N_BASE_URL, "error": str(e)[:100]}


async def trigger_webhook(action_type: str, campaign_name: str, platform: str, details: dict = None) -> dict:
    """Trigger the marketing action webhook in n8n."""
    payload = {
        "action_type": action_type,
        "campaign_name": campaign_name,
        "platform": platform,
        "details": details or {},
        "source": "ai_marketing_platform",
    }

    await activity_bus.publish({
        "type": "tools_used", "agent": "n8n",
        "detail": f"n8n: {action_type} → {campaign_name} ({platform})",
    })

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(settings.N8N_WEBHOOK_URL, json=payload)
            result = resp.json() if resp.status_code == 200 else {"error": resp.text[:200]}

            await activity_bus.publish({
                "type": "response_complete", "agent": "n8n",
                "detail": f"n8n completed: {action_type} on {campaign_name}",
            })

            return {"triggered": True, "status_code": resp.status_code, "response": result}
    except Exception as e:
        await activity_bus.publish({
            "type": "error", "agent": "n8n",
            "detail": f"n8n error: {str(e)[:100]}",
        })
        return {"triggered": False, "error": str(e)[:200]}


async def send_alert(alert_type: str, campaign_name: str, severity: str, metrics: dict = None) -> dict:
    """Send an alert to the n8n alert pipeline for notification routing."""
    payload = {
        "alert_type": alert_type,
        "campaign_name": campaign_name,
        "severity": severity,
        "metrics": metrics or {},
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{settings.N8N_BASE_URL}/webhook/marketing-alert",
                json=payload,
            )
            await activity_bus.publish({
                "type": "tools_used", "agent": "n8n",
                "detail": f"Alert sent: [{severity.upper()}] {campaign_name} — {alert_type}",
            })
            return {"sent": True, "response": resp.json() if resp.status_code == 200 else {}}
    except Exception as e:
        return {"sent": False, "error": str(e)[:100]}


async def ensure_workflows_active():
    """Activate all workflows via API key (call on app startup)."""
    if not settings.N8N_API_KEY:
        return {"status": "no_api_key"}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            wf_resp = await client.get(
                f"{settings.N8N_BASE_URL}/api/v1/workflows",
                headers=_headers(),
            )
            if wf_resp.status_code != 200:
                return {"status": "api_error", "code": wf_resp.status_code}

            activated = []
            for w in wf_resp.json().get("data", []):
                if not w.get("active"):
                    r = await client.post(
                        f"{settings.N8N_BASE_URL}/api/v1/workflows/{w['id']}/activate",
                        headers=_headers(),
                    )
                    activated.append({"id": w["id"], "name": w["name"], "status": r.status_code})

            return {"status": "ok", "activated": activated}
    except Exception as e:
        return {"status": "error", "error": str(e)[:100]}
