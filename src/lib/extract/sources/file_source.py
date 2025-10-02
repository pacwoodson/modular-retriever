import glob
from typing import List
from pydantic import BaseModel

from lib.extract.types import Document
from lib.extract.source import Source
from lib.utils.files import read_file
from lib.utils.hash import hash_string

class FileSourceConfig(BaseModel):
    root_folder: str
    glob_pattern: str
    file_extension: str

class FileSource(Source):
    config: FileSourceConfig
    files: List[str]
    
    def __init__(self, config: FileSourceConfig):
        super().__init__()
        self.config = config
        self.files = glob.glob(f'{config.root_folder}{config.glob_pattern}', recursive=True)

    def fetch_by_id(self, id: str | int) -> Document | None:
        content = read_file(f'{self.config.root_folder}/{id}.{self.config.file_extension}')
        return Document(
            id=str(id),
            content=content,
            content_hash=hash_string(content),
        )
    
    def fetch_by_ids(self, ids: list[str] | list[int]) -> list[Document | None]:
        return [self.fetch_by_id(id) for id in ids]
    
    def fetch_many(self, limit = 10, cursor = None) -> tuple[list[Document], int]:
        offset = cursor if cursor is not None else 0

        return (
            [
                Document(
                    id=file.replace(self.config.root_folder, '').replace(f'.{self.config.file_extension}', ''),
                    content=content,
                    content_hash=hash_string(content),
                ) for file, content in [
                    (file, read_file(file)) for file in self.files[offset:offset+limit]
                ]
            ],
            offset+limit
        )
    
    def count(self):
        return len(self.files)
    