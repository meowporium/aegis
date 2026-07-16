"""
Thin async wrapper around the Neo4j driver. Strategist is the primary writer
(building attack paths); the API layer reads from it for the Attack Graph UI.

Graph model (foundation):
  (:Host)-[:OBSERVED_ON]->(:Event)
  (:Identity)-[:PERFORMED]->(:Event)
  (:Event)-[:PRECEDED_BY]->(:Event)          # temporal chaining within a threat
  (:Threat)-[:INVOLVES]->(:Host|:Identity)
  (:Threat)-[:MAPPED_TO]->(:MitreTechnique)
  (:Threat)-[:PREDICTED_NEXT]->(:MitreTechnique)   # Strategist's forecast edges
"""
from __future__ import annotations

from neo4j import AsyncGraphDatabase

from app.core.config import settings


class Neo4jClient:
    def __init__(self) -> None:
        self._driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI, auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )

    async def close(self) -> None:
        await self._driver.close()

    async def run_query(self, query: str, **params) -> list[dict]:
        async with self._driver.session() as session:
            result = await session.run(query, **params)
            return [record.data() async for record in result]

    async def upsert_threat_node(self, threat_id: str, title: str, severity: str) -> None:
        await self.run_query(
            """
            MERGE (t:Threat {id: $threat_id})
            SET t.title = $title, t.severity = $severity, t.updated_at = datetime()
            """,
            threat_id=threat_id,
            title=title,
            severity=severity,
        )

    async def link_threat_to_technique(
        self, threat_id: str, technique_id: str, relationship: str = "MAPPED_TO"
    ) -> None:
        await self.run_query(
            f"""
            MERGE (t:Threat {{id: $threat_id}})
            MERGE (m:MitreTechnique {{id: $technique_id}})
            MERGE (t)-[:{relationship}]->(m)
            """,
            threat_id=threat_id,
            technique_id=technique_id,
        )

    async def get_attack_graph_for_threat(self, threat_id: str) -> list[dict]:
        return await self.run_query(
            """
            MATCH (t:Threat {id: $threat_id})-[r]->(n)
            RETURN t.id AS source, type(r) AS relationship, n.id AS target, labels(n) AS target_labels
            """,
            threat_id=threat_id,
        )


neo4j_client = Neo4jClient()
