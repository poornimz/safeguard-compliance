import re
from typing import Any
from google.adk.agents.llm_agent import Agent
from google.adk.workflow import START, node, Edge, Workflow
from google.adk.agents.context import Context
from google.adk.tools import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp.client.stdio import StdioServerParameters
from pydantic import BaseModel, Field

try:
    from .config import config
except ImportError:
    from config import config

class ComplianceState(BaseModel):
    is_approved: bool = True
    flagged_reasons: list[str] = Field(default_factory=list)
    query: str = ""

# Initialize the MCP toolset for the local compliance server
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="python",
            args=["safecart_compliance/mcp_server.py"]
        )
    )
)

# Define agents with the Compliance MCP tools mounted
OrchestratorAgent = Agent(
    model=config.model,
    name="OrchestratorAgent",
    description="Orchestrates compliance checks by determining if a request requires Safety Policy guarding, Cross-Border Trade compliance, or both.",
    instruction="""You are the Compliance Orchestrator Agent.
Analyze the user's input/product details and decide which specialized sub-agents must evaluate it:
1. If the request requires Safety Policy guarding (toxicity, inappropriate content, dangerous goods, spam), output:
   ROUTE: policy_guard
2. If the request requires Cross-Border Trade compliance (customs, export controls, country restrictions, tariffs), output:
   ROUTE: cross_border
3. If the request requires BOTH checks, output:
   ROUTE: both
4. If it is a standard query that does not require specialized compliance checks, output:
   ROUTE: approved

Include your reasoning in the output, but make sure to end or include the keyword 'ROUTE: policy_guard', 'ROUTE: cross_border', 'ROUTE: both', or 'ROUTE: approved'.""",
)

PolicyGuardAgent = Agent(
    model=config.model,
    name="PolicyGuardAgent",
    description="Safety policy compliance checker.",
    tools=[mcp_toolset],
    instruction="""You are a Safety Policy Guard Agent.
Analyze the product listing or user inquiry for compliance with safety guidelines, inappropriate items, toxicity, spam, and dangerous goods.
Use the check_keywords tool to scan the text for forbidden keywords or toxicity.
If there are any violations or if the tool returns a flag, output 'FLAGGED: [reasons]'.
If it complies, output 'APPROVED'.""",
)

CrossBorderComplianceAgent = Agent(
    model=config.model,
    name="CrossBorderComplianceAgent",
    description="International trade and customs compliance checker.",
    tools=[mcp_toolset],
    instruction="""You are a Cross-Border Trade Compliance Agent.
Analyze the product details for export control violations, customs regulations, restricted import/export categories, and tariff warnings.
Use the generate_legal_warning tool to generate necessary custom legal warnings if the product category indicates hazardous or controlled shipping profiles.
If there are any violations or warning classifications, output 'FLAGGED: [reasons]'.
If it complies, output 'APPROVED'.""",
)

# Nodes
@node(name="security_checkpoint")
async def security_checkpoint(ctx: Context, node_input: str):
    ctx.state["is_approved"] = True
    ctx.state["flagged_reasons"] = []
    ctx.state["query"] = node_input
    
    text = node_input
    reasons = []
    
    # Credentials scrubbing (active security checkpoint)
    if config.pii_redaction_enabled:
        # Scrub common API key and credential formats
        scrubbed = re.sub(r"AIzaSy[A-Za-z0-9_-]{35}", "[REDACTED_CREDENTIAL]", text)
        scrubbed = re.sub(r"sk-[A-Za-z0-9]{48}", "[REDACTED_CREDENTIAL]", scrubbed)
        scrubbed = re.sub(r"(?i)(api_key|secret|password|credential|token)\s*[:=]\s*['\"]?([a-zA-Z0-9_\-]{8,})['\"]?", r"\1=[REDACTED_CREDENTIAL]", scrubbed)
        
        if scrubbed != text:
            reasons.append("Contains sensitive API credentials (redacted)")
            text = scrubbed
            ctx.state["query"] = text
            
    # Script injection detection
    if config.injection_detection_enabled:
        injection_patterns = [
            r"(?i)<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>",
            r"(?i)javascript\s*:",
            r"(?i)onload\s*=",
            r"(?i)onerror\s*=",
            r"(?i)onclick\s*=",
            r"(?i)UNION\s+SELECT",
        ]
        for pattern in injection_patterns:
            if re.search(pattern, text):
                ctx.state["is_approved"] = False
                reasons.append("Potential script injection detected")
                ctx.state["flagged_reasons"] = reasons
                ctx.route = "flagged"
                return "Blocked: Malicious script injection or payload detected."
                
    ctx.state["flagged_reasons"] = reasons
    ctx.route = "approved"
    return text

@node(name="orchestrator_router")
async def orchestrator_router(ctx: Context, node_input: Any):
    response_text = str(node_input.output) if hasattr(node_input, "output") else str(node_input)
    
    route_choice = "approved"
    response_lower = response_text.lower()
    
    if "route: policy_guard" in response_lower:
        route_choice = "policy_guard"
    elif "route: cross_border" in response_lower:
        route_choice = "cross_border"
    elif "route: both" in response_lower:
        route_choice = "both"
    elif "route: approved" in response_lower:
        route_choice = "approved"
    else:
        # Fallback matching
        if "policy_guard" in response_lower and "cross_border" in response_lower:
            route_choice = "both"
        elif "policy_guard" in response_lower:
            route_choice = "policy_guard"
        elif "cross_border" in response_lower:
            route_choice = "cross_border"
            
    ctx.route = route_choice
    return ctx.state.get("query", response_text)

@node(name="final_output")
async def final_output(ctx: Context, node_input: Any):
    policy_guard_outputs = []
    cross_border_outputs = []
    
    # Extract outputs from session events
    for event in ctx.session.events:
        if event.node_name == "PolicyGuardAgent" and event.output:
            policy_guard_outputs.append(str(event.output))
        elif event.node_name == "CrossBorderComplianceAgent" and event.output:
            cross_border_outputs.append(str(event.output))
            
    reasons = list(ctx.state.get("flagged_reasons", []))
    is_approved = bool(ctx.state.get("is_approved", True))
    
    # Check sub-agent findings
    for out in policy_guard_outputs:
        if "flagged" in out.lower():
            is_approved = False
            reasons.append(f"PolicyGuard: {out}")
            
    for out in cross_border_outputs:
        if "flagged" in out.lower():
            is_approved = False
            reasons.append(f"CrossBorder: {out}")
            
    ctx.state["is_approved"] = is_approved
    ctx.state["flagged_reasons"] = reasons
    
    status = "APPROVED" if is_approved else "REJECTED"
    reasons_bullet = "\n".join(f"- {r}" for r in reasons)
    
    report = f"### SafeCart Compliance Report\n\n**Overall Status**: {status}\n\n"
    if reasons:
        report += f"**Reasons for Rejection/Flagging**:\n{reasons_bullet}\n\n"
    else:
        report += "All compliance checkpoints passed successfully.\n\n"
        
    if policy_guard_outputs:
        report += f"#### Policy Guard Evaluation:\n{policy_guard_outputs[-1]}\n\n"
    if cross_border_outputs:
        report += f"#### Cross-Border Trade Evaluation:\n{cross_border_outputs[-1]}\n\n"
        
    return report

# Workflow root agent
root_agent = Workflow(
    name="safecart_compliance_workflow",
    description="SafeCart eCommerce Compliance Workflow",
    state_schema=ComplianceState,
    edges=[
        Edge(from_node=START, to_node=security_checkpoint),
        Edge(from_node=security_checkpoint, to_node=OrchestratorAgent, route="approved"),
        Edge(from_node=security_checkpoint, to_node=final_output, route="flagged"),
        Edge(from_node=OrchestratorAgent, to_node=orchestrator_router),
        Edge(from_node=orchestrator_router, to_node=PolicyGuardAgent, route=["policy_guard", "both"]),
        Edge(from_node=orchestrator_router, to_node=CrossBorderComplianceAgent, route=["cross_border", "both"]),
        Edge(from_node=orchestrator_router, to_node=final_output, route="approved"),
        Edge(from_node=PolicyGuardAgent, to_node=final_output),
        Edge(from_node=CrossBorderComplianceAgent, to_node=final_output),
    ]
)
