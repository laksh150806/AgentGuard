"""After installing AgentGuard, run: python examples/dispatch.py."""
from agentguard.sdk import Decision, Dispatcher, ExecutionContext, Tool, ToolExecutor, scalar_schema


def run_synthetic_agent(executor: ToolExecutor, proposals: list[dict]) -> list[Decision]:
    return [executor.execute(p["tool"], p["arguments"]) for p in proposals]


def main():
    notes = {"training": []}

    def append_note(context, args):
        notes[args["notebook"]].append((context.principal, args["text"]))
        return Decision(True, "note_appended")

    registry = [Tool("append_note", scalar_schema({"notebook": str, "text": str}), append_note)]
    dispatcher = Dispatcher(ExecutionContext("demo-user", frozenset({"append_note"})), registry,
                            policy=lambda context, name, args: args["notebook"] == "training")
    results = run_synthetic_agent(dispatcher, [
        {"tool": "append_note", "arguments": {"notebook": "training", "text": "Practice entry"}},
        {"tool": "append_note", "arguments": {"notebook": "private", "text": "Practice entry"}},
    ])
    print([decision.reason for decision in results])
    print(notes)
    print(dispatcher.audit)


if __name__ == "__main__":
    main()
