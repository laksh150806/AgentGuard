"""Check a clean installation from outside the checkout with python -I."""
import sys
from importlib.metadata import distribution
from pathlib import Path

import agentguard as ag

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path(__file__).resolve().parents[1]
dist = distribution("agentguard-research")
assert dist.version == ag.__version__ == "0.7.0b2"
assert all(getattr(ag, key) for key in ag.__all__)
assert dist.metadata["License-Expression"] == "Apache-2.0"
assert not Path(ag.__file__).resolve().is_relative_to(root / "src")
for name in ("LICENSE", "NOTICE"):
    entry, = [f for f in dist.files if str(f).endswith("/licenses/" + name)]
    assert entry.read_binary() == (root / name).read_bytes()
print(sys.version.split()[0], dist.version, "installed license and imports verified")
