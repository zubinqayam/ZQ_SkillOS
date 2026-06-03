from abc import ABC, abstractmethod
from typing import Dict, Any, List


class BaseDriver(ABC):
    @abstractmethod
    def chat(self, messages: List[Dict[str, str]], model: str = "", **kwargs) -> Dict[str, Any]:
        raise NotImplementedError
