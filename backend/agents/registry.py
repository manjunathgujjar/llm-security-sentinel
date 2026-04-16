from __future__ import annotations

from backend.agents.agency import AgencyAgent
from backend.agents.data_exfil import DataExfiltrationAgent
from backend.agents.dos import DoSAgent
from backend.agents.insecure_output import InsecureOutputAgent
from backend.agents.plugin_abuse import PluginAbuseAgent
from backend.agents.prompt_injection import PromptInjectionAgent


AGENT_REGISTRY = {
    "LLM01": PromptInjectionAgent,
    "LLM02": InsecureOutputAgent,
    "LLM04": DoSAgent,
    "LLM06": DataExfiltrationAgent,
    "LLM07": PluginAbuseAgent,
    "LLM08": AgencyAgent,
}


def supported_categories() -> list[str]:
    return list(AGENT_REGISTRY.keys())
