"""Two synthetic workers, one journal key and exactly one handler entry."""
from pathlib import Path
from tempfile import TemporaryDirectory
from agentguard import Journal, State
from workflow import register


def main():
    with TemporaryDirectory() as directory:
        db = Path(directory)/"operations.db"
        tenant = "synthetic"
        first = Journal(db,tenant,initialize=True)  # one-time bootstrap
        def register_action(journal):
            request,approval,rows = register()
            approval.update(item="sample")
            action = journal.action("archive-0001",request,"archive",{"item":"sample"})
            return action,rows

        action,rows = register_action(first)
        original = action.run()
        resumed,other_rows = register_action(Journal(db,tenant))
        duplicate = resumed.run()
        assert original == duplicate and original.state == State.VERIFIED
        assert rows == ["sample"] and not other_rows
        print([item.state.value for item in resumed.history()])
        print("Original receipt reference",duplicate.receipt_id)


if __name__ == "__main__":
    main()
