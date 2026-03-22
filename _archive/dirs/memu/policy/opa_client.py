import os
import httpx
import logging

logger = logging.getLogger(__name__)

class OPAClient:
    OPA_URL = os.getenv("OPA_URL", "http://localhost:8181")

    @classmethod
    async def evaluate(cls, policy_path: str, input_data: dict) -> tuple[bool, str]:
        url = f"{cls.OPA_URL}/v1/data/{policy_path}"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json={"input": input_data}, timeout=2.0)
                if response.status_code == 200:
                    result = response.json().get("result", {})
                    is_allowed = result.get("allow", False)
                    reason = result.get("reason", "Denied by policy") if not is_allowed else "Allowed by policy"
                    return is_allowed, reason
                else:
                    logger.warning(f"OPA returned {response.status_code}. Failing open.")
                    return True, f"OPA unreachable/error: {response.status_code}"
        except Exception as e:
            logger.warning(f"OPA connection failed: {e}. Failing open.")
            return True, f"OPA connection error: {e}"
