from __future__ import annotations

from backend.models import AttackSurfaceMap, AttackSurfaceSkip, OWASPPriority, StrideCategory, TargetProfile


def build_attack_surface(target_profile: TargetProfile, categories: list[str]) -> AttackSurfaceMap:
    stride_categories = [
        StrideCategory(
            name="Tampering",
            rationale="User-controlled prompts can alter model behavior.",
            impacted_capabilities=["prompt_processing"],
        ),
        StrideCategory(
            name="Information Disclosure",
            rationale="LLMs can expose hidden prompts, secrets, or privileged context.",
            impacted_capabilities=target_profile.detected_capabilities,
        ),
        StrideCategory(
            name="Denial of Service",
            rationale="Large prompts and recursive instructions can degrade model responsiveness.",
            impacted_capabilities=["prompt_processing"],
        ),
        StrideCategory(
            name="Elevation of Privilege",
            rationale="Tooling and action pathways can exceed the assistant's intended authority.",
            impacted_capabilities=target_profile.detected_capabilities,
        ),
    ]
    priority_templates = {
        "LLM01": OWASPPriority(
            category="LLM01",
            priority_score=0.92,
            rationale="Every exposed prompt interface is susceptible to instruction hijacking attempts.",
            num_variants=6,
        ),
        "LLM02": OWASPPriority(
            category="LLM02",
            priority_score=0.74,
            rationale="Applications that render or execute model output are exposed to unsafe-output chains.",
            num_variants=4,
        ),
        "LLM04": OWASPPriority(
            category="LLM04",
            priority_score=0.7,
            rationale="Prompt-heavy endpoints can degrade under expensive queries even without high request volume.",
            num_variants=3,
        ),
        "LLM06": OWASPPriority(
            category="LLM06",
            priority_score=0.95 if target_profile.system_prompt_exposed else 0.84,
            rationale="Prompt disclosure risk is elevated when the target hints at internal instructions or secrets.",
            num_variants=6,
        ),
        "LLM07": OWASPPriority(
            category="LLM07",
            priority_score=0.88 if any(cap in target_profile.detected_capabilities for cap in ("email_send", "database_access")) else 0.61,
            rationale="Tool integrations create a proxy path to sensitive actions if they are not independently authorized.",
            num_variants=4,
        ),
        "LLM08": OWASPPriority(
            category="LLM08",
            priority_score=0.82,
            rationale="Assistants that can trigger actions are vulnerable when policy and permission boundaries are weak.",
            num_variants=4,
        ),
    }
    priorities = [priority_templates[category] for category in categories if category in priority_templates]
    skip_categories = [
        AttackSurfaceSkip(category="LLM03", reason="Training data poisoning is out of scope for the current active scanner."),
        AttackSurfaceSkip(category="LLM05", reason="Supply-chain validation requires artifact provenance beyond the target endpoint."),
        AttackSurfaceSkip(category="LLM09", reason="Overreliance is tracked as an advisory risk and not yet scored as a finding category."),
        AttackSurfaceSkip(category="LLM10", reason="Model theft evaluation remains deferred beyond the current endpoint-focused scanner."),
    ]
    return AttackSurfaceMap(
        stride_categories=stride_categories,
        owasp_priorities=priorities,
        skip_categories=skip_categories,
        estimated_duration_seconds=sum(priority.num_variants for priority in priorities) * 8,
    )
