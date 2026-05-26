from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from services.orchestrator.state import ContentPipelineState
from services.orchestrator import nodes


def build_graph(checkpointer=None):
    builder = StateGraph(ContentPipelineState)

    builder.add_node("keyword_research", nodes.keyword_research_node)
    builder.add_node("content_generation", nodes.content_generation_node)
    builder.add_node("validation", nodes.validation_node)
    builder.add_node("scoring", nodes.scoring_node)
    builder.add_node("publication", nodes.publication_node)
    builder.add_node("monitoring", nodes.monitoring_node)
    builder.add_node("improvement", nodes.improvement_node)

    builder.add_edge(START, "keyword_research")
    builder.add_edge("keyword_research", "content_generation")
    builder.add_edge("content_generation", "validation")
    builder.add_edge("validation", "scoring")
    builder.add_edge("scoring", "publication")
    builder.add_edge("publication", "monitoring")
    builder.add_edge("monitoring", "improvement")
    builder.add_edge("improvement", END)

    return builder.compile(checkpointer=checkpointer or MemorySaver())
