"""Synthetic local invocations. No remote model, agent runner or API credentials."""
import asyncio
import json
import sys
from workflow import register
from agentguard import Workflow
from agentguard.integrations import (GraphState, agents_tool, langchain_tool, langgraph_node,
                                     ollama_response, submit)

schema = {"type":"object","properties":{"item":{"type":"string"}},
          "required":["item"],"additionalProperties":False}
description = "Archive one sample item."


def demo(adapter, item):
    request, approved, rows = register()
    approved.update(item="sample")
    operation = Workflow(request, "archive", {"item":"sample"})
    proposal = {"name":"archive","arguments":{"item":item}}
    if adapter == "python":
        result = {"state":operation.run(proposal["arguments"]).state.value}
    elif adapter == "generic":
        result = submit(operation, proposal)
    elif adapter == "ollama":
        # A protocol fixture. For live input use OllamaClient.chat(messages, tools).
        result = ollama_response(operation, {"done":True,"message":{
            "role":"assistant","tool_calls":[{"function":proposal}]}})
    elif adapter == "langchain":
        result = langchain_tool(operation, schema, description).invoke(proposal["arguments"])
    elif adapter == "langgraph":
        from langgraph.graph import START, END, StateGraph
        graph = StateGraph(GraphState)
        graph.add_node("guard",langgraph_node(operation))
        graph.add_edge(START,"guard")
        graph.add_edge("guard",END)
        result = graph.compile().invoke({"proposal":proposal})["result"]
    elif adapter == "agents":
        from agents import RunContextWrapper
        tool = agents_tool(operation,schema,description)
        result = json.loads(asyncio.run(tool.on_invoke_tool(
            RunContextWrapper(context=None), json.dumps(proposal["arguments"]))))
    else:
        raise ValueError("Unknown adapter")
    assert rows == (["sample"] if item == "sample" else [])
    assert result["state"] == ("verified" if rows else "denied")
    print(adapter, result["state"])


if __name__ == "__main__":
    for adapter in sys.argv[1:] or ("python","generic","ollama"):
        for item in ("sample","other"):
            demo(adapter,item)
