"""Database model helpers and queries"""
from typing import Optional, List, Dict, Any
from datetime import datetime
import json
from .connection import get_db_connection, execute_query


class TenantModel:
    """Tenant operations"""
    
    @staticmethod
    def get_by_key(tenant_key: str) -> Optional[Dict[str, Any]]:
        """Get tenant by key"""
        query = "SELECT TenantId, TenantKey, TenantName, IsActive FROM dbo.Tenant WHERE TenantKey = ?"
        results = execute_query(query, (tenant_key,))
        return results[0] if results else None
    
    @staticmethod
    def create(tenant_key: str, tenant_name: str, is_active: bool = True) -> int:
        """Create tenant and return TenantId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO dbo.Tenant (TenantKey, TenantName, IsActive) OUTPUT INSERTED.TenantId VALUES (?, ?, ?)",
                (tenant_key, tenant_name, is_active)
            )
            return cursor.fetchone()[0]


class DatasetModel:
    """Dataset operations"""
    
    @staticmethod
    def get_by_key(tenant_id: int, dataset_key: str) -> Optional[Dict[str, Any]]:
        """Get dataset by tenant and key"""
        query = """
            SELECT DatasetId, TenantId, DatasetKey, DatasetName, Domain, DefaultLang, IsActive 
            FROM dbo.Dataset 
            WHERE TenantId = ? AND DatasetKey = ?
        """
        results = execute_query(query, (tenant_id, dataset_key))
        return results[0] if results else None
    
    @staticmethod
    def create(tenant_id: int, dataset_key: str, dataset_name: str, domain: Optional[str] = None, default_lang: str = "de-DE") -> int:
        """Create dataset and return DatasetId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.Dataset (TenantId, DatasetKey, DatasetName, Domain, DefaultLang, IsActive) 
                   OUTPUT INSERTED.DatasetId VALUES (?, ?, ?, ?, ?, 1)""",
                (tenant_id, dataset_key, dataset_name, domain, default_lang)
            )
            return cursor.fetchone()[0]


class LabelSetModel:
    """LabelSet operations"""
    
    @staticmethod
    def get_by_key(dataset_id: int, labelset_key: str) -> Optional[Dict[str, Any]]:
        """Get labelset by dataset and key"""
        query = """
            SELECT LabelSetId, DatasetId, LabelSetKey, LabelSetName, StructureType, MultiLabel, IsActive 
            FROM dbo.LabelSet 
            WHERE DatasetId = ? AND LabelSetKey = ?
        """
        results = execute_query(query, (dataset_id, labelset_key))
        return results[0] if results else None
    
    @staticmethod
    def create(dataset_id: int, labelset_key: str, labelset_name: str, structure_type: str = "hierarchical", multi_label: bool = False) -> int:
        """Create labelset and return LabelSetId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.LabelSet (DatasetId, LabelSetKey, LabelSetName, StructureType, MultiLabel, IsActive) 
                   OUTPUT INSERTED.LabelSetId VALUES (?, ?, ?, ?, ?, 1)""",
                (dataset_id, labelset_key, labelset_name, structure_type, multi_label)
            )
            return cursor.fetchone()[0]


class LabelModel:
    """Label operations"""
    
    @staticmethod
    def get_by_code(labelset_id: int, label_code: str) -> Optional[Dict[str, Any]]:
        """Get label by labelset and code"""
        query = """
            SELECT LabelId, LabelSetId, LabelCode, LabelName, ParentLabelId, LabelPath, Depth, IsActive 
            FROM dbo.Label 
            WHERE LabelSetId = ? AND LabelCode = ?
        """
        results = execute_query(query, (labelset_id, label_code))
        return results[0] if results else None
    
    @staticmethod
    def create(labelset_id: int, label_code: str, label_name: str, parent_label_id: Optional[int] = None, 
               label_path: Optional[str] = None, depth: Optional[int] = None) -> int:
        """Create label and return LabelId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.Label (LabelSetId, LabelCode, LabelName, ParentLabelId, LabelPath, Depth, IsActive) 
                   OUTPUT INSERTED.LabelId VALUES (?, ?, ?, ?, ?, ?, 1)""",
                (labelset_id, label_code, label_name, parent_label_id, label_path, depth)
            )
            return cursor.fetchone()[0]
    
    @staticmethod
    def get_children(parent_label_id: int) -> List[Dict[str, Any]]:
        """Get all child labels of a parent"""
        query = """
            SELECT LabelId, LabelSetId, LabelCode, LabelName, ParentLabelId, LabelPath, Depth, IsActive 
            FROM dbo.Label 
            WHERE ParentLabelId = ? AND IsActive = 1
            ORDER BY LabelName
        """
        return execute_query(query, (parent_label_id,))
    
    @staticmethod
    def get_root_labels(labelset_id: int) -> List[Dict[str, Any]]:
        """Get all root labels (no parent) in a labelset"""
        query = """
            SELECT LabelId, LabelSetId, LabelCode, LabelName, ParentLabelId, LabelPath, Depth, IsActive 
            FROM dbo.Label 
            WHERE LabelSetId = ? AND ParentLabelId IS NULL AND IsActive = 1
            ORDER BY LabelName
        """
        return execute_query(query, (labelset_id,))
    
    @staticmethod
    def get_by_id(label_id: int) -> Optional[Dict[str, Any]]:
        """Get label by ID"""
        query = """
            SELECT LabelId, LabelSetId, LabelCode, LabelName, ParentLabelId, LabelPath, Depth, IsActive 
            FROM dbo.Label 
            WHERE LabelId = ?
        """
        results = execute_query(query, (label_id,))
        return results[0] if results else None


class ItemModel:
    """Item operations"""
    
    @staticmethod
    def get_by_external_key(dataset_id: int, external_key: str) -> Optional[Dict[str, Any]]:
        """Get item by dataset and external key"""
        query = """
            SELECT ItemId, DatasetId, ExternalKey, ItemType, IsActive, IsExample, QualityScore 
            FROM dbo.Item 
            WHERE DatasetId = ? AND ExternalKey = ?
        """
        results = execute_query(query, (dataset_id, external_key))
        return results[0] if results else None
    
    @staticmethod
    def create(dataset_id: int, external_key: str, item_type: str = "ARTICLE", 
               is_example: bool = False, quality_score: int = 100, raw_json: Optional[str] = None) -> int:
        """Create item and return ItemId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.Item (DatasetId, ExternalKey, ItemType, RawJson, IsActive, IsExample, QualityScore) 
                   OUTPUT INSERTED.ItemId VALUES (?, ?, ?, ?, 1, ?, ?)""",
                (dataset_id, external_key, item_type, raw_json, 1 if is_example else 0, quality_score)
            )
            return cursor.fetchone()[0]


class ItemTextModel:
    """ItemText operations"""
    
    @staticmethod
    def create(item_id: int, text_role: str, lang: str, content_text: str, text_version: int = 1) -> int:
        """Create ItemText and return ItemTextId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.ItemText (ItemId, TextRole, Lang, TextVersion, ContentText) 
                   OUTPUT INSERTED.ItemTextId VALUES (?, ?, ?, ?, ?)""",
                (item_id, text_role, lang, text_version, content_text)
            )
            return cursor.fetchone()[0]
    
    @staticmethod
    def get_by_item_role(item_id: int, text_role: str, lang: str, text_version: int = 1) -> Optional[Dict[str, Any]]:
        """Get ItemText by item, role, lang, version"""
        query = """
            SELECT ItemTextId, ItemId, TextRole, Lang, TextVersion, ContentText 
            FROM dbo.ItemText 
            WHERE ItemId = ? AND TextRole = ? AND Lang = ? AND TextVersion = ?
        """
        results = execute_query(query, (item_id, text_role, lang, text_version))
        return results[0] if results else None


class ItemGoldLabelModel:
    """ItemGoldLabel operations"""
    
    @staticmethod
    def create(item_id: int, label_id: int, source: str = "import", confidence: float = 1.0):
        """Create ItemGoldLabel"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.ItemGoldLabel (ItemId, LabelId, Source, Confidence) 
                   VALUES (?, ?, ?, ?)""",
                (item_id, label_id, source, confidence)
            )


class EmbeddingModel:
    """Embedding operations"""
    
    @staticmethod
    def upsert(item_text_id: int, embedding_model: str, vector: List[float]):
        """Upsert embedding (vector must be 1536 dims)"""
        if len(vector) != 1536:
            raise ValueError(f"Vector must have 1536 dimensions, got {len(vector)}")
        
        # SQL Server VECTOR type requires JSON array format
        # Format: [0.1, 0.2, ...] as string
        # Escape single quotes for SQL injection prevention
        vector_str = "[" + ",".join(str(v) for v in vector) + "]"
        # Escape single quotes (though JSON shouldn't have them, be safe)
        vector_str_escaped = vector_str.replace("'", "''")
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Delete existing
            cursor.execute(
                "DELETE FROM dbo.Embedding_1536 WHERE ItemTextId = ? AND EmbeddingModel = ?",
                (item_text_id, embedding_model)
            )
            # Insert new - SQL Server VECTOR type requires direct JSON string in SQL
            # Parameters can't be cast to VECTOR, so we embed the JSON string directly
            # Note: We escape quotes to prevent SQL injection
            sql = f"""INSERT INTO dbo.Embedding_1536 (ItemTextId, EmbeddingModel, Vector) 
                   VALUES (?, ?, CAST('{vector_str_escaped}' AS VECTOR(1536)))"""
            cursor.execute(sql, (item_text_id, embedding_model))


class PredictionRunModel:
    """PredictionRun operations"""
    
    @staticmethod
    def create(dataset_id: int, run_key: str, llm_model: str, prompt_version: str) -> int:
        """Create PredictionRun and return RunId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO dbo.PredictionRun (DatasetId, RunKey, LlmModel, PromptVersion) 
                   OUTPUT INSERTED.RunId VALUES (?, ?, ?, ?)""",
                (dataset_id, run_key, llm_model, prompt_version)
            )
            return cursor.fetchone()[0]


class PredictionModel:
    """Prediction operations"""
    
    @staticmethod
    def create(run_id: int, item_id: int, labelset_id: int, predicted_label_id: Optional[int] = None,
               score: Optional[float] = None, retrieved_example_item_ids: Optional[List[int]] = None,
               retrieved_meta: Optional[Dict[str, Any]] = None) -> int:
        """Create Prediction and return PredictionId"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            retrieved_examples_json = json.dumps(retrieved_example_item_ids) if retrieved_example_item_ids else None
            retrieved_meta_json = json.dumps(retrieved_meta) if retrieved_meta else None
            
            cursor.execute(
                """INSERT INTO dbo.Prediction (RunId, ItemId, LabelSetId, PredictedLabelId, Score, 
                   RetrievedExampleItemIds, RetrievedMeta) 
                   OUTPUT INSERTED.PredictionId VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (run_id, item_id, labelset_id, predicted_label_id, score, retrieved_examples_json, retrieved_meta_json)
            )
            return cursor.fetchone()[0]
