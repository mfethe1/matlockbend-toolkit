# Testing Guide - Trading Bot

## Running Tests

### Quick Start
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=term-missing

# Run specific test file
pytest tests/test_risk_manager.py

# Run with verbose output
pytest -v
```

## Test Structure

```
tests/
├── __init__.py
├── test_config.py           # Configuration validation tests
├── test_risk_manager.py     # Risk management logic tests
├── test_unusual_whales.py   # UnusualWhales API integration tests
└── test_massive_client.py   # Massive.com API integration tests
```

## Test Coverage

### Risk Manager Tests
- Position size validation ($500-$5K)
- Aggregate risk limits ($15K max)
- Daily kill-switch (-$2K)
- Max concurrent positions (5)
- State persistence (JSON)
- Position tracking and updates

### API Client Tests
- UnusualWhales flow data fetching
- Massive.com options chain retrieval
- Massive.com Greeks (delta, gamma, theta, vega)
- Error handling and retries
- Rate limiting

### Config Tests
- API key validation
- Risk parameter bounds
- Environment variable overrides

## Writing New Tests

### Test Template
```python
import pytest
from risk_manager import RiskManager

def test_feature_name():
    """Test description"""
    # Arrange
    manager = RiskManager()
    
    # Act
    result = manager.some_method()
    
    # Assert
    assert result == expected_value
```

### Fixtures
```python
@pytest.fixture
def risk_manager():
    """Provide a fresh RiskManager instance"""
    return RiskManager()

def test_with_fixture(risk_manager):
    # Use the fixture
    assert risk_manager.get_total_risk() == 0
```

## Mocking External APIs

### UnusualWhales Mock
```python
from unittest.mock import patch, Mock

@patch('unusual_whales.requests.get')
def test_flow_fetch(mock_get):
    mock_response = Mock()
    mock_response.json.return_value = {
        'data': [{'ticker': 'AAPL', 'premium': 100000}]
    }
    mock_get.return_value = mock_response
    
    client = UnusualWhalesClient('fake-key')
    flow = client.get_options_flow('AAPL')
    assert len(flow) == 1
```

## CI/CD Integration

### GitHub Actions (when repo exists)
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
      - run: pip install -r requirements.txt
      - run: pytest --cov
```

## Test-Driven Development

1. **Write failing test first**
   ```python
   def test_new_feature():
       assert new_function() == expected_result  # This will fail
   ```

2. **Implement minimal code to pass**
   ```python
   def new_function():
       return expected_result
   ```

3. **Refactor and improve**
   - Clean up code
   - Add edge case tests
   - Optimize performance

## Performance Testing

### Benchmark Example
```python
import time

def test_risk_check_performance():
    """Ensure risk checks complete in <50ms"""
    manager = RiskManager()
    
    start = time.time()
    result = manager.can_open_position(ticker='AAPL', risk=1000)
    duration = time.time() - start
    
    assert duration < 0.05  # 50ms
```

## Integration Tests

### Full Workflow Test
```python
def test_end_to_end_position_lifecycle():
    """Test complete position flow"""
    manager = RiskManager()
    
    # Open position
    assert manager.can_open_position('AAPL', 1000)
    manager.open_position('AAPL', 1000, entry_price=150.0)
    
    # Check state
    assert manager.get_total_risk() == 1000
    assert len(manager.get_active_positions()) == 1
    
    # Close position
    manager.close_position('AAPL', exit_price=160.0)
    assert manager.get_total_risk() == 0
```

## Debugging Failed Tests

### Verbose Output
```bash
pytest -vv -s  # Show print statements
```

### Drop into debugger on failure
```bash
pytest --pdb
```

### Run only failed tests
```bash
pytest --lf  # last failed
```

## Best Practices

1. **Test one thing per test**
   - Each test should verify a single behavior
   - Makes failures easier to diagnose

2. **Use descriptive names**
   - `test_risk_manager_rejects_position_exceeding_5k_limit`
   - Not: `test_risk_1`

3. **Arrange-Act-Assert pattern**
   - Set up test data
   - Execute the code
   - Verify the results

4. **Mock external dependencies**
   - Don't make real API calls in tests
   - Keep tests fast and deterministic

5. **Test edge cases**
   - Zero values
   - Negative values
   - Maximum values
   - Empty inputs

## Continuous Testing

### Watch mode (requires pytest-watch)
```bash
pip install pytest-watch
ptw
```

This will re-run tests automatically when files change.

## Pre-commit Hooks

```bash
# .git/hooks/pre-commit
#!/bin/bash
pytest
if [ $? -ne 0 ]; then
    echo "Tests failed. Commit aborted."
    exit 1
fi
```

## Coverage Goals

- **Target:** 80%+ code coverage
- **Critical paths:** 100% coverage (risk management, position tracking)
- **Report:** `pytest --cov --cov-report=html` (generates htmlcov/ directory)

---

**Last Updated:** 2026-02-11 11:54 EST
