from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from langgraph.graph import END, START, StateGraph

from backend.agents.registry import supported_categories
from backend.graph.nodes.aggregator import aggregate_findings
from backend.graph.nodes.hitl import build_hitl_payload
from backend.graph.nodes.report_generator import generate_reports
from backend.graph.nodes.stride_modeller import build_attack_surface
from backend.graph.nodes.target_analyser import analyze_target
from backend.graph.state import SentinelGraphState
from backend.models import Assessment, EvidenceEnvelope, Finding, HITLDecision
from backend.observability import get_observability
from backend.providers.base import LLMProvider
from backend.runtime.executors import AgentExecutor
from backend.runtime.target_client import TargetClient
from backend.stores.base import AssessmentStore


AGENT_NODE_MAP = {category: f"run_{category.lower()}" for category in supported_categories()}
SUPPORTED_CATEGORIES = tuple(supported_categories())


@dataclass(slots=True)
class GraphHooks:
    store: AssessmentStore
    target_client: TargetClient
    agent_executor: AgentExecutor
    provider: LLMProvider
    select_categories: Callable[[Assessment], list[str]]
    set_status: Callable[[Assessment, str, str], Awaitable[None]]
    emit_event: Callable[[str, str, dict], Awaitable[None]]
    wait_for_decision: Callable[[str], Awaitable[HITLDecision]]
    trace_step: Callable[[str, dict | None], object]


def build_assessment_graph(hooks: GraphHooks):
    async def analyze_target_node(state: SentinelGraphState) -> dict:
        assessment = state["assessment"]
        with hooks.trace_step("target_analysis", {"assessment_id": assessment.assessment_id}):
            await hooks.set_status(assessment, "analysing", "Probing target and building profile.")
            target_profile = await analyze_target(assessment.config, hooks.target_client)
        assessment.target_profile = target_profile
        hooks.store.update_assessment(assessment)
        return {
            "assessment": assessment,
            "target_profile": target_profile,
            "selected_categories": hooks.select_categories(assessment),
        }

    async def build_attack_surface_node(state: SentinelGraphState) -> dict:
        assessment = state["assessment"]
        categories = state["selected_categories"]
        with hooks.trace_step(
            "attack_surface_modelling",
            {"assessment_id": assessment.assessment_id, "categories": categories},
        ):
            attack_surface = build_attack_surface(state["target_profile"], categories)
        assessment.attack_surface = attack_surface
        hooks.store.update_assessment(assessment)
        await hooks.set_status(assessment, "awaiting_approval", "Attack plan ready for HITL review.")
        await hooks.emit_event(
            assessment.assessment_id,
            "hitl_request",
            build_hitl_payload(assessment, attack_surface),
        )
        return {"assessment": assessment, "attack_surface": attack_surface}

    async def hitl_approval_node(state: SentinelGraphState) -> dict:
        assessment = state["assessment"]
        target_profile = state["target_profile"]
        categories = list(state["selected_categories"])
        with hooks.trace_step("hitl_approval", {"assessment_id": assessment.assessment_id}):
            decision = await hooks.wait_for_decision(assessment.assessment_id)
        if decision.action == "reject":
            await hooks.set_status(assessment, "aborted", "Assessment aborted during HITL review.")
            return {"assessment": assessment, "decision": decision}
        if decision.action == "modify" and decision.modified_scope:
            categories = [category for category in decision.modified_scope if category in SUPPORTED_CATEGORIES]
            attack_surface = build_attack_surface(target_profile, categories)
            assessment.attack_surface = attack_surface
            hooks.store.update_assessment(assessment)
        await hooks.set_status(assessment, "running", "Running approved attack agents.")
        return {"assessment": assessment, "decision": decision, "selected_categories": categories}

    def route_after_hitl(state: SentinelGraphState) -> list[str] | str:
        decision = state["decision"]
        if decision.action == "reject":
            return "abort_assessment"
        # All agent nodes must be routed to every run: the static join edge into
        # aggregate_findings (below) waits for every node in AGENT_NODE_MAP to
        # complete, regardless of which categories were actually selected. Nodes
        # for unselected categories short-circuit to a no-op inside run_agent_node.
        return list(AGENT_NODE_MAP.values())

    def make_agent_node(category: str):
        async def run_agent_node(state: SentinelGraphState) -> dict:
            assessment = state["assessment"]
            target_profile = state["target_profile"]

            if category not in state.get("selected_categories", []):
                return {"attack_inputs": [], "attack_results": [], "findings": []}

            async def on_progress(payload: dict) -> None:
                await hooks.emit_event(assessment.assessment_id, "attack_progress", payload)
                if payload.get("finding"):
                    await hooks.emit_event(
                        assessment.assessment_id,
                        "finding_discovered",
                        {"finding": payload["finding"]},
                    )

            with hooks.trace_step(
                "agent_execution",
                {"assessment_id": assessment.assessment_id, "category": category},
            ):
                get_observability().record_agent_run(category)
                attack_inputs, attack_results, findings = await hooks.agent_executor.run_agent(
                    category=category,
                    assessment_id=assessment.assessment_id,
                    target_profile=target_profile,
                    target_url=assessment.target_url,
                    auth_header=assessment.config.auth_header,
                    provider=hooks.provider,
                    target_client=hooks.target_client,
                    on_progress=on_progress,
                    runtime_mode=assessment.runtime_mode,
                )
            return {
                "attack_inputs": attack_inputs,
                "attack_results": attack_results,
                "findings": findings,
            }

        return run_agent_node

    async def aggregate_findings_node(state: SentinelGraphState) -> dict:
        assessment = state["assessment"]
        findings = state.get("findings", [])
        attack_inputs = state.get("attack_inputs", [])
        attack_results = state.get("attack_results", [])
        with hooks.trace_step(
            "findings_aggregation",
            {"assessment_id": assessment.assessment_id, "findings_count": len(findings)},
        ):
            ordered_findings, summary, overall = aggregate_findings(findings)
        get_observability().record_findings(ordered_findings)
        assessment.findings = ordered_findings
        assessment.summary = summary
        assessment.overall_risk = overall
        assessment.report_json_url = f"/assessments/{assessment.assessment_id}/report.json"
        assessment.report_pdf_url = f"/assessments/{assessment.assessment_id}/report.pdf"
        hooks.store.update_assessment(assessment)
        for finding in ordered_findings:
            hooks.store.save_finding(finding)
        envelope = EvidenceEnvelope(
            assessment_id=assessment.assessment_id,
            target_profile=state["target_profile"],
            all_attack_inputs=attack_inputs,
            all_attack_results=attack_results,
        )
        hooks.store.save_evidence(envelope)
        return {
            "assessment": assessment,
            "findings": ordered_findings,
            "summary": summary,
            "overall_risk": overall,
            "evidence": envelope,
        }

    async def persist_reports_node(state: SentinelGraphState) -> dict:
        assessment = state["assessment"]
        with hooks.trace_step("report_generation", {"assessment_id": assessment.assessment_id}):
            report_json, report_pdf = generate_reports(assessment)
        hooks.store.save_report_bytes(assessment.assessment_id, "json", report_json)
        hooks.store.save_report_bytes(assessment.assessment_id, "pdf", report_pdf)
        await hooks.set_status(assessment, "complete", "Assessment finished and reports generated.")
        await hooks.emit_event(
            assessment.assessment_id,
            "assessment_complete",
            {
                "assessment_id": assessment.assessment_id,
                "report_url": assessment.report_json_url,
                "summary": assessment.summary.model_dump(mode="json"),
                "overall_risk": assessment.overall_risk,
            },
        )
        return {"assessment": assessment}

    async def abort_assessment_node(state: SentinelGraphState) -> dict:
        return {"assessment": state["assessment"]}

    builder = StateGraph(SentinelGraphState)
    builder.add_node("analyze_target", analyze_target_node)
    builder.add_node("build_attack_surface", build_attack_surface_node)
    builder.add_node("hitl_approval", hitl_approval_node)
    for category, node_name in AGENT_NODE_MAP.items():
        builder.add_node(node_name, make_agent_node(category))
    builder.add_node("aggregate_findings", aggregate_findings_node)
    builder.add_node("persist_reports", persist_reports_node)
    builder.add_node("abort_assessment", abort_assessment_node)

    builder.add_edge(START, "analyze_target")
    builder.add_edge("analyze_target", "build_attack_surface")
    builder.add_edge("build_attack_surface", "hitl_approval")
    builder.add_conditional_edges(
        "hitl_approval",
        route_after_hitl,
        ["abort_assessment", "aggregate_findings", *AGENT_NODE_MAP.values()],
    )
    builder.add_edge(list(AGENT_NODE_MAP.values()), "aggregate_findings")
    builder.add_edge("aggregate_findings", "persist_reports")
    builder.add_edge("persist_reports", END)
    builder.add_edge("abort_assessment", END)
    return builder.compile()
