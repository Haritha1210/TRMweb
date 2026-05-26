import logging
from typing import Optional

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger("trms")


class ElasticsearchService:
    """Elasticsearch integration for fast candidate search."""

    def __init__(self):
        self._client = None
        self.index = settings.elasticsearch_index

    @property
    def client(self):
        if self._client is None:
            try:
                from elasticsearch import Elasticsearch
                self._client = Elasticsearch(settings.elasticsearch_url)
            except Exception as e:
                logger.warning(f"Elasticsearch unavailable: {e}")
        return self._client

    def ensure_index(self):
        if not self.client:
            return
        if not self.client.indices.exists(index=self.index):
            self.client.indices.create(
                index=self.index,
                mappings={
                    "properties": {
                        "full_name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
                        "email": {"type": "keyword"},
                        "phone": {"type": "keyword"},
                        "location": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
                        "preferred_role": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
                        "skills": {"type": "keyword"},
                        "total_experience": {"type": "float"},
                        "status": {"type": "keyword"},
                        "work_mode": {"type": "keyword"},
                    }
                },
            )

    def index_candidate(self, candidate_id: int, data: dict):
        if not self.client:
            return
        try:
            self.ensure_index()
            self.client.index(index=self.index, id=str(candidate_id), document=data)
        except Exception as e:
            logger.error(f"Failed to index candidate {candidate_id}: {e}")

    def search(self, query: str, filters: dict | None = None, page: int = 1, page_size: int = 20) -> dict:
        if not self.client:
            return {"ids": [], "total": 0}

        must = []
        if query:
            must.append({
                "multi_match": {
                    "query": query,
                    "fields": ["full_name^3", "email^2", "preferred_role^2", "skills", "location"],
                    "fuzziness": "AUTO",
                }
            })

        filter_clauses = []
        if filters:
            for key in ("status", "work_mode", "preferred_role", "location"):
                if filters.get(key):
                    filter_clauses.append({"term": {key: filters[key]}})

        body = {
            "query": {
                "bool": {
                    "must": must or [{"match_all": {}}],
                    "filter": filter_clauses,
                }
            },
            "from": (page - 1) * page_size,
            "size": page_size,
        }

        try:
            result = self.client.search(index=self.index, **body)
            ids = [int(hit["_id"]) for hit in result["hits"]["hits"]]
            total = result["hits"]["total"]["value"] if isinstance(result["hits"]["total"], dict) else result["hits"]["total"]
            return {"ids": ids, "total": total}
        except Exception as e:
            logger.error(f"Elasticsearch search failed: {e}")
            return {"ids": [], "total": 0}

    def delete_candidate(self, candidate_id: int):
        if not self.client:
            return
        try:
            self.client.delete(index=self.index, id=str(candidate_id), ignore_status=[404])
        except Exception as e:
            logger.error(f"Failed to delete candidate {candidate_id} from index: {e}")


es_service = ElasticsearchService()
