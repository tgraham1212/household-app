"""Rebuild the synthetic demo profile.

Run from the project folder:  uv run python tools/seed_demo.py [--seed N]
The same thing is available as:  uv run household demo
"""

from __future__ import annotations

import argparse

from household import demo
from household.profiles import ProfileStore


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=demo.DEFAULT_SEED)
    arguments = parser.parse_args()
    store = ProfileStore()
    demo.build(store, arguments.seed)
    print(f"Built the demo profile at {store.path(demo.DEMO_NAME)}")
    print(f"Its password is {demo.DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
