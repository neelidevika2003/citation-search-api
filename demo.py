from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app

with TemporaryDirectory() as directory, TestClient(create_app(Path(directory) / "demo.db")) as client:
    client.put("/documents/returns", json={"title": "Store handbook", "body":
        "Receipts can be downloaded from the order page.\n\nRefunds are processed within seven days."}).raise_for_status()
    print(client.get("/search", params={"q": "refund"}).json())
