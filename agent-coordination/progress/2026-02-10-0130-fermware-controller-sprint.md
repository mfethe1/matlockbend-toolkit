# 2026-02-10 01:30 — FermWare Controller — 15-min sprint

## Goal
Make simulator output more realistic + testable by preventing physically-impossible negative/noisy readings and enabling deterministic runs.

## Shipped
- Added injectable RNG (`rng: Optional[random.Random]`) to `BioreactorSimulator` for reproducible simulations/tests.
- Enhanced `_add_noise()` to support optional physical bounds (min/max) and clamped key OPC-like tags accordingly.
- Added `tests/test_bioreactor.py` to assert tags are within physical bounds.

## Tests
- `pytest` (all passing)

## Files changed
- `projects/fermware-controller/src/fermware/simulator/bioreactor.py`
- `projects/fermware-controller/tests/test_bioreactor.py`
