from qdrant_client import QdrantClient
from qdrant_client.http import models

from app.config import settings


def get_client() -> QdrantClient:
    return QdrantClient(url=settings.QDRANT_URL)


def ensure_collection_exists() -> None:
    client = get_client()

    collections = client.get_collections().collections
    collection_names = [c.name for c in collections]

    if settings.COLLECTION_NAME not in collection_names:
        client.create_collection(
            collection_name=settings.COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=settings.EMBEDDING_DIM,
                distance=models.Distance.COSINE,
            ),
        )
        print(f"Created collection: {settings.COLLECTION_NAME}")
    else:
        print(f"Collection already exists: {settings.COLLECTION_NAME}")


def upsert_vectors(points: list[dict]) -> None:
    client = get_client()

    qdrant_points = [
        models.PointStruct(
            id=point["id"],
            vector=point["vector"],
            payload=point["payload"],
        )
        for point in points
    ]

    client.upsert(
        collection_name=settings.COLLECTION_NAME,
        points=qdrant_points,
    )


def search_similar(query_vector: list[float], top_k: int = 5) -> list[dict]:
    client = get_client()

    response = client.query_points(
        collection_name=settings.COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
    )

    return [
        {
            "id": point.id,
            "score": point.score,
            "payload": point.payload,
        }
        for point in response.points
    ]


def delete_by_source(source: str) -> None:
    client = get_client()

    client.delete(
        collection_name=settings.COLLECTION_NAME,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="source",
                        match=models.MatchValue(value=source),
                    )
                ]
            )
        ),
    )
    
def document_exists(document_id: str) -> bool:
    client = get_client()

    result = client.count(
        collection_name=settings.COLLECTION_NAME,
        count_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchValue(value=document_id),
                )
            ]
        ),
        exact=True,
    )
    return result.count > 0


def count_document_chunks(document_id: str) -> int:
    client = get_client()

    result = client.count(
        collection_name=settings.COLLECTION_NAME,
        count_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchValue(value=document_id),
                )
            ]
        ),
        exact=True,
    )
    return result.count


def get_document_source(document_id: str) -> str | None:
    client = get_client()

    points, _ = client.scroll(
        collection_name=settings.COLLECTION_NAME,
        scroll_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchValue(value=document_id),
                )
            ]
        ),
        limit=1,
        with_payload=True,
        with_vectors=False,
    )
    if not points:
        return None
    return points[0].payload.get("source")
