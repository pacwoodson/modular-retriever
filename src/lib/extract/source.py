from abc import abstractmethod
from typing import Any, List
from lib.extract.types import Document
from lib.vector_db.types import PointPayload

class Source:
    def fetch_by_id(self, id: str | int) -> Document:
        return self.fetch_by_ids([id])[0] # type: ignore
    
    @abstractmethod
    def fetch_by_ids(self, ids: list[str] | list[int])-> List[Document]:
        pass

    @abstractmethod
    def fetch_many(self, limit: int = 10, cursor: Any = None)-> tuple[List[Document], Any]:
        pass

    @abstractmethod
    def count(self) -> int:
        pass