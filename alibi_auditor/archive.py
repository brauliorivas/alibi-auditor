import json
import logging
import os
import re
import urllib.request
import uuid

from .config import ROOT


def upload(case, connection_id, folder_id):
    if not re.fullmatch(r"[\w-]+", connection_id):
        raise ValueError("Invalid Box connection ID")
    filename = case["id"] + ".json"
    boundary = uuid.uuid4().hex
    attributes = json.dumps({"name": filename, "parent": {"id": folder_id}})
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="attributes"\r\n\r\n'
        f'{attributes}\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; '
        f'filename="{filename}"\r\nContent-Type: application/json\r\n\r\n'
        f'{json.dumps(case, ensure_ascii=False)}\r\n--{boundary}--\r\n'
    ).encode()
    url = f"https://api.sprites.dev/v1/gateway/box/{connection_id}/upload/files/content"
    request = urllib.request.Request(url, data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
    with urllib.request.urlopen(request, timeout=15) as response:
        if not json.load(response).get("entries"):
            raise ValueError("Box did not return a file receipt")


def file_case(case):
    try:
        connection_id = os.getenv("BOX_CONNECTION_ID")
        if not connection_id:
            file = ROOT / "box-id"
            if not file.exists():
                return "Saved in your docket"
            connection_id = file.read_text().strip()
        upload(case, connection_id, os.getenv("BOX_FOLDER", "0"))
        return "Archived in Box"
    except (OSError, ValueError, AttributeError) as error:
        logging.warning("Box filing failed for %s (%s)", case["id"], type(error).__name__)
        return "Saved in your docket · Box filing unsuccessful"
