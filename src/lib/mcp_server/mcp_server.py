from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP
from lib.engine.engine import Engine

class SearchResultMCP(BaseModel):
    document_id: str
    chunk_content: str
    score: float

def get_mcp_server(engine: Engine):
    """Get the MCP server for the given engine."""
    mcp_server = FastMCP("modular-rag")
    
    engine.load()
    retriever = engine.retriever()

    @mcp_server.tool()
    async def search(query: str) -> list[SearchResultMCP]:
        """Search for documents similar to the query.

        Args:
            query: The query to search for.
        """
        search_outcome = retriever.search(query)
       
        results = [
            SearchResultMCP(
                document_id=result.document.id,
                chunk_content=result.point_payload.chunk_content,
                score=result.score,
            )
            for result in search_outcome.results
        ]

        return results

    return mcp_server
