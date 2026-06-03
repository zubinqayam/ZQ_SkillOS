import os
from typing import Dict, Any, List, Optional
import openai
from openai import OpenAI
from skillos.adapters.base import BaseDriver


class OpenAIDriver(BaseDriver):
    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.getenv("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OpenAI API key not provided and OPENAI_API_KEY not set")
        self.client = OpenAI(api_key=key)

    def chat(self, messages: List[Dict[str, str]], model: str = "gpt-4o-mini", **kwargs) -> Dict[str, Any]:
        try:
            response = self.client.chat.completions.create(
                model=model, messages=messages, timeout=30, **kwargs
            )
            usage_data = {}
            if response.usage:
                if hasattr(response.usage, "model_dump"):
                    usage_data = response.usage.model_dump()
                elif hasattr(response.usage, "dict"):
                    usage_data = response.usage.dict()
                else:
                    usage_data = {
                        "prompt_tokens":      getattr(response.usage, "prompt_tokens", None),
                        "completion_tokens":  getattr(response.usage, "completion_tokens", None),
                        "total_tokens":       getattr(response.usage, "total_tokens", None),
                    }
            return {"content": response.choices[0].message.content, "model": response.model, "usage": usage_data}

        # Fix 5: added AuthenticationError and APIConnectionError
        except openai.AuthenticationError as e:
            return {"content": f"Authentication failed: {e}", "model": model, "usage": {}, "error": "authentication"}
        except openai.APIConnectionError as e:
            return {"content": f"Connection error: {e}", "model": model, "usage": {}, "error": "connection"}
        except openai.RateLimitError as e:
            return {"content": f"Rate limit exceeded: {e}", "model": model, "usage": {}, "error": "rate_limit"}
        except openai.APITimeoutError as e:
            return {"content": f"API timeout: {e}", "model": model, "usage": {}, "error": "timeout"}
        except openai.APIError as e:
            return {"content": f"API error: {e}", "model": model, "usage": {}, "error": "api_error"}
        except Exception as e:
            return {"content": f"Driver failure: {e}", "model": model, "usage": {}, "error": "driver_failure"}
