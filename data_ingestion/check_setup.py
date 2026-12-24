"""Check that this computer can reach MongoDB and Bedrock. Changes nothing.

python -m data_ingestion.check_setup
"""

from botocore.exceptions import BotoCoreError, ClientError
from pymongo.errors import PyMongoError

from core_nori import clients, config, search


def check_mongodb():
    try:
        clients.passages_collection().database.command("ping")
    except PyMongoError as error:
        if "auth" in str(error).lower():
            return "the user name or password in .env is wrong."
        return (
            "can't reach it. In Atlas, check the IP Access List and that the "
            f"cluster isn't paused. ({type(error).__name__})"
        )
    return None


def check_bedrock():
    try:
        numbers = search.embed(clients.bedrock_client(), "hello brain")
    except (BotoCoreError, ClientError) as error:
        return f'try running "aws login" again. AWS said: {error}'
    if len(numbers) != config.EMBED_SIZE:
        return f"expected {config.EMBED_SIZE} numbers but got {len(numbers)}."
    return None


def main():
    problems = 0
    for name, check in [("MongoDB", check_mongodb), ("Bedrock", check_bedrock)]:
        problem = check()
        problems += problem is not None
        print(f"{name}: {'OK' if problem is None else 'PROBLEM, ' + problem}")
    if problems:
        raise SystemExit(1)
    print("Everything is connected!")


if __name__ == "__main__":
    main()
