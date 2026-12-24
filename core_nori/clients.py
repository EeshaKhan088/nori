"""Connections to the two services we use: AWS Bedrock and MongoDB."""

import boto3
from botocore.config import Config
from pymongo import MongoClient

from core_nori import config


def bedrock_client():
    """Uses the sign-in from "aws login", so there's no AWS key in our code."""
    return boto3.client(
        "bedrock-runtime",
        region_name=config.AWS_REGION,
        # Slow down politely if AWS says we're going too fast.
        config=Config(retries={"mode": "adaptive", "max_attempts": 10}),
    )


def passages_collection():
    """A collection is like a folder of documents. Ours holds book passages."""
    client = MongoClient(config.mongodb_uri(), serverSelectionTimeoutMS=15000)
    return client[config.DATABASE][config.COLLECTION]
