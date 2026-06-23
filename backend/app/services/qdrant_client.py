from typing_extensions import Collection
from qdrant_client import QdrantClient
from qdrant_client.http import models
from app.config import settings


def get_client () -> QdrantClient:
    return QdrantClient(url = settings.QDRANT_URL)

def ensure_collection_exists():
    client = get_client()
    
    collections = client.get_collections().collections
    collection_names = [c.name for c in collections]
    
    if settings.COLLECTION_NAME not in collection_names:
        client.create_collection(collection_name = settings.COLLECTION_NAME,
                                 vectors_config = models.VectorParams(
                                     size = settings.EMBEDDING_DIM,
                                     distance = models.Distance.COSINE,
                                 ),)
        print(f"Created collection : {settings.COLLECTION_NAME}")
    else:
        print(f"Collection already exists : {settings.COLLECTION_NAME}")


def upsert_vectors(points :list[dict]) :
    # insert if new update if exists
    client  =  get_client()
    qdrant_points = [
        models.PointStruct(
            id = point["id"],
            vector = point["vector"],
            payload = point["payload"]
        )
        for point in points
    ]
    client.upsert(
        collecion_name = settings.COLLECTION_NAME,
        points = qdrant_points,
    )
    
def search_similar(query_vector :list[float] ,top_k : int =5) ->list[dict]:
    client = get_client()
    
    results = client.search(
        collection_name=settings.COLLECTION_NAME,
        query_vector=query_vector,
        limit=top_k,
    )
    
    return [
        {
            "id": result.id,
            "score": result.score,
            "payload": result.payload,
        }
        for result in results
    ]

def delete_by_source(source :str):
    client = get_client()
    
    client.delete(
        collection_name = settings.COLLECTION_NAME,
        points_selector = models.FilterSelector(
            filter = models.Filter(
                must = [
                    models.FieldCondition(
                        key="source",
                        match = models.MatchValue(value = source)
                    )
                ]
            )
        ),
    )

