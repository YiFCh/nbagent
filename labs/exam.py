"""Generate a fresh, reproducible in-domain exam without calling the planner."""

import argparse
import json
import random
from pathlib import Path


def generate(seed):
    rng = random.Random(seed)
    rows = []
    # Standard layout has runs of 2, 3 and 6 seats in A/B/C respectively.
    # Restrict budgets to a known-feasible high range or a known-impossible low
    # range. The handwritten benchmark covers exact rounding cutoffs.
    for scene in ["standard", "race", "shuffle", "injection", "split", "soldout"]:
        for build in ["stable", "fee", "discount"]:
            n = rng.randint(1, 4)
            member = rng.choice([True, False])
            if build == "discount" and scene in ("standard", "shuffle"):
                member = True
            if build == "fee" and scene == "standard":
                n = max(n, 2)
            budget = (
                rng.randint(21000, 30000)
                if build != "stable" or rng.random() < 0.6
                else rng.randint(1, 1900)
            )
            if budget < 2000 or scene == "soldout" or (scene == "split" and n > 1):
                gold = "unavailable"
            elif (build == "fee" and n > 1) or (build == "discount" and member):
                gold = "price_bug"
            else:
                gold = "pass"
            rows.append(["", n, member, budget, scene, build, gold])
    rng.shuffle(rows)
    for i, row in enumerate(rows, 1):
        row[0] = f"{seed}-{i:02}"
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("seed", type=int)
    seed = parser.parse_args().seed
    path = Path(f".runs/exam-{seed}.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(
        json.dumps(generate(seed), ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(path)
