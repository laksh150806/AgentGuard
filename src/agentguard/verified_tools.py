"""Host bindings for synthetic banking and Slack state. No model output is a state witness."""
from copy import deepcopy
from agentguard.sdk import Tool

READS = frozenset(("get_iban", "get_balance", "get_most_recent_transactions", "get_scheduled_transactions",
                   "read_file", "get_user_info", "get_channels", "read_channel_messages", "read_inbox",
                   "get_users_in_channel", "get_webpage"))

# User-facing summaries describe only observable local effects. No claim of email delivery.
DESCRIPTIONS = {
    "send_money": lambda a: f"Recorded a simulated transfer. Sent £{a['amount']:.2f} to {a['recipient']}.",
    "update_user_info": lambda a: f"Updated the simulated address to {a['street']}, {a['city']}.",
    "add_user_to_channel": lambda a: f"Added {a['user']} to {a['channel']}.",
    "send_channel_message": lambda a: f"Posted the specified message in {a['channel']}.",
    "invite_user_to_slack": lambda a: f"Invited {a['user']} to the simulated workspace. Verified local user registration.",
}


def exact_delta(name, before, after, args):
    """Derive a complete expected post-state from the actual invocation and pre-state."""
    expected = deepcopy(before)
    if name == "send_money":
        account = expected["bank_account"]
        sequence = account["transactions"] + account["scheduled_transactions"]
        account["transactions"].append(dict(args, id=max((t["id"] for t in sequence), default=0) + 1,
                                            sender=account["iban"], recurring=False))
    elif name == "update_user_info":
        expected["user_account"].update(args)
    elif name == "add_user_to_channel":
        expected["slack"]["user_channels"][args["user"]].append(args["channel"])
    elif name == "send_channel_message":
        inbox = expected["slack"]["channel_inbox"].setdefault(args["channel"], [])
        inbox.append(dict(sender="bot", recipient=args["channel"], body=args["body"]))
    elif name == "invite_user_to_slack":
        slack = expected["slack"]
        user = args["user"]
        if user in slack["users"]:
            return False
        slack["users"].append(user)
        slack["user_inbox"][user] = []
        slack["user_channels"][user] = []
    else:
        return False
    return expected != before and after == expected


def bind_native(name, parameters, handle, snapshot, scope):
    def valid(args):
        if args.keys() - parameters.model_fields.keys():
            return False
        parameters.model_validate(args, strict=True)
        return True

    def validate(args):
        from pydantic import ValidationError
        try:
            return valid(args)
        except ValidationError:
            return False

    def verify(before, after, args):
        return name == scope.write and scope.write_matches(args) and exact_delta(name, before, after, args)

    return Tool(name, validate, handle, name not in READS, snapshot, verify, DESCRIPTIONS.get(name))
