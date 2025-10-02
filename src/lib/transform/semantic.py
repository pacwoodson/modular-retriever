class SemanticBase():
    def __init__(self):
        pass

    def derive(self, content: str, semantic_type: str) -> str:
        if semantic_type != 'raw':
            raise ValueError(f"Semantic type {semantic_type} not supported")
        
        return content