from datetime import datetime
from pydantic import BaseModel
from app.schemas.common import OrmModel


class CsvPreviewOut(BaseModel):
    file_name: str
    columns: list[str]
    suggested_mapping: dict[str, str]
    sample_rows: list[dict]
    total_rows: int


class CsvImportOut(OrmModel):
    id: int
    company_id: int
    file_name: str
    total_rows: int
    imported_rows: int
    duplicate_rows: int
    error_rows: int
    column_mapping_json: dict
    status: str
    created_at: datetime


class CsvImportErrorOut(OrmModel):
    id: int
    csv_import_id: int
    row_number: int
    field_name: str
    error_message: str
    raw_row_json: dict
