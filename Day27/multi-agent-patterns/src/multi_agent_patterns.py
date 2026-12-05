
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# ============================================================
# SHARED HELPERS
# ============================================================

def calculate_gc_content(sequence: str) -> float:
    """Return GC percentage for a DNA sequence."""
    sequence = sequence.upper()

    if not sequence:
        raise ValueError("Sequence cannot be empty")

    invalid = set(sequence) - set("ATGC")
    if invalid:
        raise ValueError(f"Invalid DNA characters: {invalid}")

    gc_count = sequence.count("G") + sequence.count("C")
    return round((gc_count / len(sequence)) * 100, 2)


def reverse_complement(sequence: str) -> str:
    """Return the reverse complement of a DNA sequence."""
    sequence = sequence.upper()

    invalid = set(sequence) - set("ATGC")
    if invalid:
        raise ValueError(f"Invalid DNA characters: {invalid}")

    complement = str.maketrans("ATGC", "TACG")
    return sequence.translate(complement)[::-1]


# ============================================================
# PATTERN A: SUPERVISOR / ROUTER
# ============================================================

class RouterState(TypedDict, total=False):
    question: str
    sequence: str
    selected_specialist: str
    answer: str


def supervisor(state: RouterState) -> dict:
    """
    Inspect the request and choose one specialist.
    This is deterministic routing for the prototype.
    """
    question = state["question"].lower()

    if any(word in question for word in
           ["gc content", "reverse complement", "dna sequence"]):
        specialist = "sequence"

    elif any(word in question for word in
             ["gene", "genome", "chromosome", "genomics"]):
        specialist = "genomics"

    elif any(word in question for word in
             ["mean", "median", "standard deviation", "statistics"]):
        specialist = "statistics"

    else:
        specialist = "general"

    return {"selected_specialist": specialist}


def sequence_specialist(state: RouterState) -> dict:
    sequence = state.get("sequence", "")

    if not sequence:
        return {"answer": "Please provide a DNA sequence."}

    gc = calculate_gc_content(sequence)
    rev_comp = reverse_complement(sequence)

    return {
        "answer": (
            f"Sequence specialist:\n"
            f"GC content: {gc}%\n"
            f"Reverse complement: {rev_comp}"
        )
    }


def genomics_specialist(state: RouterState) -> dict:
    return {
        "answer": (
            "Genomics specialist:\n"
            "A genome is the complete set of genetic material "
            "in an organism. Genes are functional regions of DNA."
        )
    }


def statistics_specialist(state: RouterState) -> dict:
    return {
        "answer": (
            "Statistics specialist:\n"
            "For biological data, start by examining the mean, "
            "median, standard deviation, and sample size."
        )
    }


def general_specialist(state: RouterState) -> dict:
    return {
        "answer": (
            "General specialist:\n"
            "This prototype supports questions about DNA sequences, "
            "genomics, and basic statistics."
        )
    }


def route_to_specialist(state: RouterState) -> str:
    return state["selected_specialist"]


def build_router_graph():
    builder = StateGraph(RouterState)

    builder.add_node("supervisor", supervisor)
    builder.add_node("sequence", sequence_specialist)
    builder.add_node("genomics", genomics_specialist)
    builder.add_node("statistics", statistics_specialist)
    builder.add_node("general", general_specialist)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_to_specialist,
        {
            "sequence": "sequence",
            "genomics": "genomics",
            "statistics": "statistics",
            "general": "general",
        },
    )

    builder.add_edge("sequence", END)
    builder.add_edge("genomics", END)
    builder.add_edge("statistics", END)
    builder.add_edge("general", END)

    return builder.compile()


# ============================================================
# PATTERN B: PLANNER / EXECUTOR
# ============================================================

class PlannerState(TypedDict, total=False):
    question: str
    sequence: str
    plan: list[str]
    current_step: int
    step_results: list[str]
    final_answer: str


def planner(state: PlannerState) -> dict:
    """
    Break the request into an ordered list of steps.
    A real planner could use an LLM to create this plan.
    """
    sequence = state.get("sequence", "")

    if sequence:
        plan = [
            "validate_sequence",
            "calculate_gc",
            "reverse_complement",
        ]
    else:
        plan = ["explain_genome"]

    return {
        "plan": plan,
        "current_step": 0,
        "step_results": [],
    }


def executor(state: PlannerState) -> dict:
    """Execute exactly one step from the plan."""
    step = state["plan"][state["current_step"]]
    sequence = state.get("sequence", "").upper()

    if step == "validate_sequence":
        invalid = set(sequence) - set("ATGC")

        if not sequence or invalid:
            return {
                "current_step": len(state["plan"]),
                "step_results": (
                    state.get("step_results", [])
                    + [f"Invalid DNA sequence: {sequence}"]
                ),
            }
        result = f"Sequence validation successful: {sequence}"

    elif step == "calculate_gc":
        result = f"GC content: {calculate_gc_content(sequence)}%"

    elif step == "reverse_complement":
        result = f"Reverse complement: {reverse_complement(sequence)}"

    elif step == "explain_genome":
        result = (
            "A genome is the complete genetic material "
            "of an organism."
        )

    else:
        result = f"Unknown step: {step}"

    return {
        "current_step": state["current_step"] + 1,
        "step_results": state.get("step_results", []) + [result],
    }


def continue_or_finish(state: PlannerState) -> str:
    if state["current_step"] < len(state["plan"]):
        return "execute"
    return "finish"


def finish_plan(state: PlannerState) -> dict:
    return {
        "final_answer": "\n".join(state["step_results"])
    }


def build_planner_executor_graph():
    builder = StateGraph(PlannerState)

    builder.add_node("planner", planner)
    builder.add_node("executor", executor)
    builder.add_node("finish", finish_plan)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "executor")

    builder.add_conditional_edges(
        "executor",
        continue_or_finish,
        {
            "execute": "executor",
            "finish": "finish",
        },
    )

    builder.add_edge("finish", END)

    return builder.compile()


# ============================================================
# PATTERN C: SPECIALIST AGENTS
# ============================================================

class SpecialistState(TypedDict, total=False):
    question: str
    sequence: str

    genomics_finding: str
    sequence_finding: str
    statistics_finding: str

    combined_answer: str


def genomics_agent(state: SpecialistState) -> dict:
    return {
        "genomics_finding": (
            "Genomics: DNA stores hereditary information. "
            "Genes are functional regions within DNA."
        )
    }


def sequence_agent(state: SpecialistState) -> dict:
    sequence = state.get("sequence", "")

    if not sequence:
        finding = "Sequence analysis: No DNA sequence provided."
    else:
        gc = calculate_gc_content(sequence)
        finding = (
            f"Sequence analysis: Length={len(sequence)}, "
            f"GC content={gc}%."
        )

    return {"sequence_finding": finding}


def statistics_agent(state: SpecialistState) -> dict:
    sequence = state.get("sequence", "")

    if sequence:
        gc = calculate_gc_content(sequence)
        at = 100 - gc
        finding = (
            f"Statistics: GC proportion={gc}%, "
            f"AT proportion={round(at, 2)}%."
        )
    else:
        finding = (
            "Statistics: Provide measurements or a sequence "
            "before calculating descriptive statistics."
        )

    return {"statistics_finding": finding}


def aggregate_findings(state: SpecialistState) -> dict:
    """Combine outputs from all three independent specialists."""
    findings = [
        state["genomics_finding"],
        state["sequence_finding"],
        state["statistics_finding"],
    ]

    return {"combined_answer": "\n\n".join(findings)}


def build_specialist_graph():
    builder = StateGraph(SpecialistState)

    builder.add_node("genomics_agent", genomics_agent)
    builder.add_node("sequence_agent", sequence_agent)
    builder.add_node("statistics_agent", statistics_agent)
    builder.add_node("aggregate", aggregate_findings)

    # All three specialists receive the same input.
    # They run in parallel because they are independent.
    builder.add_edge(START, "genomics_agent")
    builder.add_edge(START, "sequence_agent")
    builder.add_edge(START, "statistics_agent")

    # Aggregation happens after the specialist branches complete.
    builder.add_edge(
        ["genomics_agent", "sequence_agent", "statistics_agent"],
        "aggregate",
    )

    builder.add_edge("aggregate", END)

    return builder.compile()


# ============================================================
# RUN ALL THREE PROTOTYPES
# ============================================================

if __name__ == "__main__":
    sequence = "ATGCGATC"

    print("\n========== PATTERN A: SUPERVISOR / ROUTER ==========")

    router = build_router_graph()

    router_result = router.invoke({
        "question": "Calculate GC content of this DNA sequence",
        "sequence": sequence,
    })

    print("Selected:", router_result["selected_specialist"])
    print(router_result["answer"])

    print("\n========== PATTERN B: PLANNER / EXECUTOR ==========")

    planner_executor = build_planner_executor_graph()

    planner_result = planner_executor.invoke({
        "question": "Analyze this DNA sequence",
        "sequence": sequence,
    })

    print("Plan:", planner_result["plan"])
    print(planner_result["final_answer"])

    print("\n========== PATTERN C: SPECIALIST AGENTS ==========")

    specialists = build_specialist_graph()

    specialist_result = specialists.invoke({
        "question": "Analyze this DNA sequence from multiple perspectives",
        "sequence": sequence,
    })

    print(specialist_result["combined_answer"])
