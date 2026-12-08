import json
import os
import shutil
import uuid
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import DATA_DIR
from app.core.security import get_current_user
from app.database.orm_models import DatasetUpload
from app.database.session import get_db
from preprocess import run_agri_preprocessing_pipeline

router = APIRouter(prefix="/api/v1/datasets", tags=["Dataset Management"])


def _serialize_dataset(d: DatasetUpload) -> dict:
    summary = {}
    if d.validation_summary:
        try:
            summary = json.loads(d.validation_summary)
        except Exception:
            summary = {}
    return {
        "id": d.id,
        "filename": d.filename,
        "filepath": d.filepath,
        "file_size": d.file_size,
        "status": d.status,
        "row_count": d.row_count,
        "missing_values": d.missing_values,
        "duplicates_removed": d.duplicates_removed or 0,
        "columns_found": d.columns_found,
        "validation_summary": summary,
        "uploaded_by": d.uploaded_by,
        "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
    }


@router.post("/upload")
async def upload_dataset_csv(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = Path(file.filename or "").name
    if not filename or Path(filename).suffix.lower() != ".csv":
        raise HTTPException(status_code=400, detail="Only CSV datasets are accepted")

    user_id = int(current_user["sub"])
    raw_dir = DATA_DIR / "raw"
    processed_dir = DATA_DIR / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    storage_name = f"{user_id}_{uuid.uuid4().hex}_{filename}"
    raw_path = raw_dir / storage_name
    with open(raw_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer, length=1024 * 1024)

    file_size = os.path.getsize(raw_path)
    if file_size == 0 or file_size > 25 * 1024 * 1024:
        os.remove(raw_path)
        raise HTTPException(status_code=413, detail="CSV files must be between 1 byte and 25 MB")
    processed_path = processed_dir / f"clean_{storage_name}"

    preprocess_result = run_agri_preprocessing_pipeline(str(raw_path), str(processed_path))
    if preprocess_result["status"] != "Completed":
        if os.path.exists(raw_path):
            os.remove(raw_path)
        raise HTTPException(status_code=422, detail=preprocess_result.get("error", "Dataset could not be processed"))

    record = DatasetUpload(
        filename=filename,
        filepath=str(processed_path),
        file_size=file_size,
        status=preprocess_result["status"],
        row_count=preprocess_result.get("row_count", 0),
        missing_values=preprocess_result.get("missing_values", 0),
        duplicates_removed=preprocess_result.get("duplicates_removed", 0),
        columns_found=preprocess_result.get("columns_found", ""),
        validation_summary=json.dumps(preprocess_result),
        uploaded_by=user_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "filename": file.filename,
        "size": file_size,
        "status": preprocess_result["status"],
        "metrics": preprocess_result,
    }


@router.get("")
def list_datasets(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = int(current_user["sub"])
    if current_user.get("role") == "Admin":
        rows = db.query(DatasetUpload).order_by(DatasetUpload.uploaded_at.desc()).all()
    else:
        rows = (
            db.query(DatasetUpload)
            .filter(DatasetUpload.uploaded_by == user_id)
            .order_by(DatasetUpload.uploaded_at.desc())
            .all()
        )
    return [_serialize_dataset(r) for r in rows]


@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: int,
    limit: int = 10,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dataset = db.query(DatasetUpload).filter(DatasetUpload.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset upload metadata not found")
    user_id = int(current_user["sub"])
    if dataset.uploaded_by != user_id and current_user.get("role") not in {"Admin", "Agriculture Expert"}:
        raise HTTPException(status_code=403, detail="Not authorized to inspect this dataset")
    if not os.path.exists(dataset.filepath):
        raise HTTPException(status_code=404, detail="Processed dataset file no longer exists on disk")

    df = pd.read_csv(dataset.filepath)
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols]
    preview_df = df.head(max(1, min(limit, 50))).fillna("")
    return {
        "dataset": _serialize_dataset(dataset),
        "shape": {"rows": int(len(df)), "columns": int(len(df.columns))},
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "sample_rows": preview_df.to_dict(orient="records"),
    }


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dataset = db.query(DatasetUpload).filter(DatasetUpload.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset upload metadata not found")

    user_id = int(current_user["sub"])
    if dataset.uploaded_by != user_id and current_user.get("role") != "Admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this dataset")

    if os.path.exists(dataset.filepath):
        try:
            os.remove(dataset.filepath)
        except Exception:
            pass

    processed_filename = os.path.basename(dataset.filepath)
    raw_filename = processed_filename.removeprefix("clean_")
    raw_file = DATA_DIR / "raw" / raw_filename
    if os.path.exists(raw_file):
        try:
            os.remove(raw_file)
        except Exception:
            pass

    db.delete(dataset)
    db.commit()
    return {"message": "Dataset deleted successfully"}
