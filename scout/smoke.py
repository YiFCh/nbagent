"""Local integration exercise, offline sample only."""

import sys
import time
from io import BytesIO
from pathlib import Path

import httpx
from openpyxl import load_workbook


def smoke(port):
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}", timeout=10, trust_env=False
    ) as client:
        data = Path("samples/brief.json").read_bytes()

        def create():
            return (
                client.post(
                    "/batches",
                    content=data,
                    headers={"Content-Type": "application/json"},
                )
                .raise_for_status()
                .json()["id"]
            )

        key = create()
        assert key == create()
        for _ in range(90):
            batch = client.get("/batches/" + key).raise_for_status().json()
            if all(x["state"] == "done" for x in batch["items"]):
                break
            time.sleep(0.5)
        content = client.get(f"/batches/{key}/jobs.xlsx").raise_for_status().content
        book = load_workbook(BytesIO(content))
        assert book.worksheets[0].max_row == 31
        print(key, book.sheetnames, book.worksheets[0].max_row - 1)


if __name__ == "__main__":
    smoke(int(sys.argv[1]))
