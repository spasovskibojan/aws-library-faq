import json
import logging
import os

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, HTTPException

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("library-faq")

BUCKET = os.environ["FAQ_BUCKET"]
FAQ_KEY = "faq.json"

app = FastAPI(title="Library FAQ")
s3 = boto3.client("s3")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/faq")
def read_faq():
    try:
        response = s3.get_object(Bucket=BUCKET, Key=FAQ_KEY)
    except (BotoCoreError, ClientError) as error:
        logger.error("S3 read failed: %s", error)
        raise HTTPException(status_code=502, detail="FAQ storage unavailable") from error
    logger.info("FAQ loaded from S3")
    return json.load(response["Body"])
