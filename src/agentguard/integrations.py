"""Optional, single-operation framework bindings. Only the host constructs the workflow."""
from copy import deepcopy
import json
from typing import TypedDict

from .model import parse_response
from .policy import unique_object
from .workflow import Workflow, WorkflowError


class Proposal(TypedDict):
    name: str
    arguments: dict


class GraphState(TypedDict, total=False):
    proposal: Proposal
    result: dict


def submit(operation: Workflow, proposal: Proposal) -> dict:
    """Only accept an explicit named proposal. Never default missing arguments to host terms."""
    if (type(proposal) is not dict or proposal.keys() != {"name","arguments"}
            or proposal["name"] != operation.tool or type(proposal["arguments"]) is not dict):
        raise WorkflowError("Invalid action proposal")
    outcome = operation.run(deepcopy(proposal["arguments"]))
    return {"state":outcome.state.value, "reason":outcome.reason,
            "receipt":outcome.receipt.export() if outcome.receipt else None}


def ollama_response(operation: Workflow, response: dict) -> dict:
    """Consume one completed Ollama chat response from the loopback client."""
    _, calls = parse_response(response)
    if len(calls) != 1:
        raise WorkflowError("Expected exactly one proposal")
    fn = calls[0]["function"]
    return submit(operation, {"name":fn["name"],"arguments":fn["arguments"]})


def langchain_tool(operation: Workflow, schema: dict, description: str):
    from langchain_core.tools import StructuredTool

    def invoke(**kwargs):
        return submit(operation, {"name":operation.tool,"arguments":kwargs})

    return StructuredTool.from_function(invoke, name=operation.tool, description=description,
                                        args_schema=deepcopy(schema))


def langgraph_node(operation: Workflow):
    def run(state: GraphState) -> GraphState:
        return {"result":submit(operation, state["proposal"])}
    return run


def agents_tool(operation: Workflow, schema: dict, description: str):
    from agents import FunctionTool

    async def invoke(context, arguments: str) -> str:
        args = json.loads(arguments, object_pairs_hook=unique_object)
        return json.dumps(submit(operation, {"name":operation.tool,"arguments":args}))

    return FunctionTool(name=operation.tool, description=description,
                        params_json_schema=deepcopy(schema), on_invoke_tool=invoke)
