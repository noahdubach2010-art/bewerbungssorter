"""Local end-to-end demo server simulating S3 + DynamoDB while running real Lambda + Gemini."""

from __future__ import annotations

import io
import json
import os
import sys
import threading
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import quote

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
WEBAPP_DIR = ROOT_DIR / "webapp"
LAMBDA_DIR = ROOT_DIR / "lambda"

for p in (str(WEBAPP_DIR), str(LAMBDA_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(ROOT_DIR / ".env")

import app as webapp_module  # noqa: E402
from handler import process_s3_record  # noqa: E402

LOCAL_ROOT = ROOT_DIR / ".local_demo"
LOCAL_S3_DIR = LOCAL_ROOT / "s3"
LOCAL_DDB_FILE = LOCAL_ROOT / "dynamodb.json"
LOCK = threading.Lock()


def _ensure_storage() -> None:
    for folder in ("eingang", "top-kandidaten", "nachpruefung", "absage", "fehler"):
        (LOCAL_S3_DIR / folder).mkdir(parents=True, exist_ok=True)
    if not LOCAL_DDB_FILE.exists():
        LOCAL_DDB_FILE.write_text("{}", encoding="utf-8")


def _load_ddb() -> Dict[str, Dict[str, Any]]:
    _ensure_storage()
    return json.loads(LOCAL_DDB_FILE.read_text(encoding="utf-8"))


def _save_ddb(data: Dict[str, Dict[str, Any]]) -> None:
    def _default(obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return float(obj)
        raise TypeError(f"Not JSON serializable: {type(obj)}")

    LOCAL_DDB_FILE.write_text(json.dumps(data, indent=2, default=_default), encoding="utf-8")


class LocalDynamoDBTable:
    """File-backed mock of a DynamoDB Table supporting put/get/update/scan/query."""

    def put_item(self, Item: Dict[str, Any]) -> Dict[str, Any]:
        with LOCK:
            data = _load_ddb()
            data[Item["candidate_id"]] = json.loads(
                json.dumps(Item, default=lambda v: float(v) if isinstance(v, Decimal) else str(v))
            )
            _save_ddb(data)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_item(self, Key: Dict[str, Any]) -> Dict[str, Any]:
        with LOCK:
            data = _load_ddb()
            item = data.get(Key["candidate_id"])
        return {"Item": item} if item else {}

    def delete_item(self, Key: Dict[str, Any]) -> Dict[str, Any]:
        with LOCK:
            data = _load_ddb()
            data.pop(Key["candidate_id"], None)
            _save_ddb(data)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def update_item(
        self,
        Key: Dict[str, Any],
        UpdateExpression: str = "",
        ExpressionAttributeNames: Dict[str, str] | None = None,
        ExpressionAttributeValues: Dict[str, Any] | None = None,
        ReturnValues: str = "ALL_NEW",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        names = ExpressionAttributeNames or {}
        values = ExpressionAttributeValues or {}
        with LOCK:
            data = _load_ddb()
            cid = Key["candidate_id"]
            item = data.get(cid)
            if not item:
                return {}
            expr = UpdateExpression.strip()
            if expr.upper().startswith("SET "):
                assignments = expr[4:].split(",")
                for part in assignments:
                    if "=" not in part:
                        continue
                    lhs, rhs = (seg.strip() for seg in part.split("=", 1))
                    field_name = names.get(lhs, lhs)
                    raw_val = values.get(rhs)
                    item[field_name] = json.loads(
                        json.dumps(
                            raw_val,
                            default=lambda v: float(v) if isinstance(v, Decimal) else str(v),
                        )
                    )
            data[cid] = item
            _save_ddb(data)
        return {"Attributes": item}

    def scan(self, **kwargs: Any) -> Dict[str, Any]:
        with LOCK:
            items = list(_load_ddb().values())
        return {"Items": items}

    def query(self, **kwargs: Any) -> Dict[str, Any]:
        expr = kwargs.get("KeyConditionExpression")
        category = None
        if expr is not None and hasattr(expr, "_values") and len(expr._values) == 2:
            category = expr._values[1]
        with LOCK:
            items = list(_load_ddb().values())
        if category is not None:
            items = [i for i in items if i.get("category") == category]
        reverse = not kwargs.get("ScanIndexForward", True)
        items.sort(key=lambda x: x.get("score", 0), reverse=reverse)
        return {"Items": items}


class LocalS3Client:
    """Disk-backed mock of S3 that triggers the real Lambda handler on eingang/ uploads."""

    def __init__(self, ddb_table: LocalDynamoDBTable, trigger_lambda: bool = True) -> None:
        self.ddb_table = ddb_table
        self.trigger_lambda = trigger_lambda
        _ensure_storage()

    def _path_for_key(self, key: str) -> Path:
        clean = key.lstrip("/").replace("..", "")
        return LOCAL_S3_DIR / clean

    def upload_fileobj(self, fileobj: io.BytesIO, bucket: str, key: str, **kwargs: Any) -> None:
        target = self._path_for_key(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(fileobj.read())

        if self.trigger_lambda and key.startswith("eingang/") and key.lower().endswith(".pdf"):
            event_record = {
                "s3": {
                    "bucket": {"name": bucket},
                    "object": {"key": quote(key, safe="/")},
                }
            }
            threading.Thread(
                target=process_s3_record,
                args=(event_record,),
                kwargs={"s3_client": self, "dynamodb_table": self.ddb_table},
                daemon=True,
            ).start()

    def put_object(self, Bucket: str, Key: str, Body: bytes | str, **kwargs: Any) -> Dict[str, Any]:
        target = self._path_for_key(Key)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = Body.encode("utf-8") if isinstance(Body, str) else Body
        target.write_bytes(payload)

        if self.trigger_lambda and Key.startswith("eingang/") and Key.lower().endswith("_bundle.json"):
            event_record = {
                "s3": {
                    "bucket": {"name": Bucket},
                    "object": {"key": quote(Key, safe="/")},
                }
            }
            threading.Thread(
                target=process_s3_record,
                args=(event_record,),
                kwargs={"s3_client": self, "dynamodb_table": self.ddb_table},
                daemon=True,
            ).start()
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_object(self, Bucket: str, Key: str) -> Dict[str, Any]:
        path = self._path_for_key(Key)
        if not path.exists():
            raise FileNotFoundError(f"Local S3 key not found: {Key}")
        return {"Body": io.BytesIO(path.read_bytes())}

    def copy_object(self, Bucket: str, CopySource: Dict[str, str], Key: str, **kwargs: Any) -> None:
        src = self._path_for_key(CopySource["Key"])
        dst = self._path_for_key(Key)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())

    def delete_object(self, Bucket: str, Key: str) -> None:
        path = self._path_for_key(Key)
        if path.exists():
            path.unlink()

    def list_objects_v2(self, Bucket: str, Prefix: str = "") -> Dict[str, Any]:
        base = self._path_for_key(Prefix)
        contents: List[Dict[str, str]] = []
        if base.exists() and base.is_dir():
            for f in base.rglob("*"):
                if f.is_file() and f.name.lower() not in {"desktop.ini", ".ds_store", "thumbs.db"}:
                    rel = f.relative_to(LOCAL_S3_DIR).as_posix()
                    contents.append({"Key": rel})
        return {"Contents": contents}

    def generate_presigned_url(self, ClientMethod: str, Params: Dict[str, Any], ExpiresIn: int = 300) -> str:
        key = Params["Key"]
        return f"/local-s3/{quote(key, safe='/')}"


def create_local_app():
    ddb = LocalDynamoDBTable()
    s3 = LocalS3Client(ddb_table=ddb)

    app = webapp_module.app
    webapp_module.set_dependency_override(webapp_module.get_s3_client, lambda: s3)
    webapp_module.set_dependency_override(webapp_module.get_dynamodb_table, lambda: ddb)
    app.extensions["local_s3_dir_provider"] = lambda: LOCAL_S3_DIR

    return app


if __name__ == "__main__":
    port = int(os.environ.get("LOCAL_DEMO_PORT", "8000"))
    local_app = create_local_app()
    print(f"Lokale Flask-Demo startet unter http://127.0.0.1:{port}")
    local_app.run(host="127.0.0.1", port=port, threaded=True)