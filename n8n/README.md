# n8n Workflow Automation

## Setup

1. Start n8n: `n8n start` (runs on http://localhost:5678)
2. Import the workflow: Go to n8n UI > Import from file > select `marketing_workflow.json`
3. Configure the webhook URLs to point to our FastAPI backend at `http://localhost:8000`

## Workflows

### Marketing Agent Orchestration Workflow
- **Trigger**: Cron schedule (every hour) or manual
- **Steps**:
  1. Call Campaign Health Agent to check for anomalies
  2. If anomalies found, call Budget Agent for reallocation suggestions
  3. Send results to the dashboard via webhook
  4. Log all agent actions

### Campaign Health Monitor
- Runs every hour
- Calls POST /api/agents/chat with "Are there any campaign performance issues?"
- If response contains "CRITICAL", triggers alert workflow

## Integration Points
- Our FastAPI backend exposes REST endpoints that n8n calls via HTTP Request nodes
- n8n can be used for scheduling agent runs, chaining multi-agent workflows, and sending notifications
