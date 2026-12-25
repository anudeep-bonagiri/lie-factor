#!/bin/sh
# Numbers the write-up may quote that are about the repository. Results are in results/ and gallery/numbers.json.
cd "$(dirname "$0")/.."
printf '{"commits": %s, "tests": %s, "tracked_files": %s}\n' "$(git rev-list --count HEAD)" "$(grep -c '^def test' tests/*.py)" "$(git ls-files | wc -l | tr -d ' ')" | tee docs/facts.json
