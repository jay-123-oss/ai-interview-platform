"""Durable PostgreSQL-backed LangGraph checkpointer (survives service restarts)."""

from __future__ import annotations

import pickle
from typing import Any, Iterator, Optional, Sequence

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
)

from shared_python.db import get_conn


class PostgresCheckpointSaver(BaseCheckpointSaver):
    """Persists LangGraph checkpoints in PostgreSQL `langgraph_checkpoints`."""

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        ns = config["configurable"].get("checkpoint_ns", "")
        ckpt_id = config["configurable"].get("checkpoint_id")

        with get_conn() as conn:
            if ckpt_id:
                row = conn.execute(
                    """
                    SELECT checkpoint_id, parent_checkpoint_id, checkpoint_data, metadata_data
                    FROM langgraph_checkpoints
                    WHERE thread_id = %s AND checkpoint_ns = %s AND checkpoint_id = %s
                    """,
                    (thread_id, ns, ckpt_id),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT checkpoint_id, parent_checkpoint_id, checkpoint_data, metadata_data
                    FROM langgraph_checkpoints
                    WHERE thread_id = %s AND checkpoint_ns = %s
                    ORDER BY created_at DESC
                    LIMIT 1
                    """,
                    (thread_id, ns),
                ).fetchone()

        if not row:
            return None

        checkpoint: Checkpoint = pickle.loads(bytes(row["checkpoint_data"]))
        metadata: CheckpointMetadata = pickle.loads(bytes(row["metadata_data"]))
        parent_cfg = (
            {
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_ns": ns,
                    "checkpoint_id": row["parent_checkpoint_id"],
                }
            }
            if row["parent_checkpoint_id"]
            else None
        )
        return CheckpointTuple(
            config={
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_ns": ns,
                    "checkpoint_id": row["checkpoint_id"],
                }
            },
            checkpoint=checkpoint,
            metadata=metadata,
            parent_config=parent_cfg,
        )

    def list(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        if not config:
            return iter([])
        thread_id = config["configurable"]["thread_id"]
        ns = config["configurable"].get("checkpoint_ns", "")
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT checkpoint_id, parent_checkpoint_id, checkpoint_data, metadata_data
                FROM langgraph_checkpoints
                WHERE thread_id = %s AND checkpoint_ns = %s
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (thread_id, ns, limit or 20),
            ).fetchall()
        items = []
        for row in rows:
            items.append(
                CheckpointTuple(
                    config={
                        "configurable": {
                            "thread_id": thread_id,
                            "checkpoint_ns": ns,
                            "checkpoint_id": row["checkpoint_id"],
                        }
                    },
                    checkpoint=pickle.loads(bytes(row["checkpoint_data"])),
                    metadata=pickle.loads(bytes(row["metadata_data"])),
                )
            )
        return iter(items)

    def put(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        thread_id = config["configurable"]["thread_id"]
        ns = config["configurable"].get("checkpoint_ns", "")
        ckpt_id = checkpoint["id"]
        parent_id = config["configurable"].get("checkpoint_id")

        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO langgraph_checkpoints (
                    thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id,
                    checkpoint_data, metadata_data
                ) VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (thread_id, checkpoint_ns, checkpoint_id) DO NOTHING
                """,
                (
                    thread_id,
                    ns,
                    ckpt_id,
                    parent_id,
                    pickle.dumps(checkpoint),
                    pickle.dumps(metadata),
                ),
            )
        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": ns,
                "checkpoint_id": ckpt_id,
            }
        }

    def put_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[tuple[str, Any]],
        task_id: str,
        task_path: str = "",
    ) -> None:
        return None
