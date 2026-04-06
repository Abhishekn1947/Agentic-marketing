"""AWS Bedrock LLM factory for marketing agents."""
from langchain_aws import ChatBedrockConverse
from backend.app.config import settings


def get_haiku() -> ChatBedrockConverse:
    """Cheap model for most agents (~$0.003/query)."""
    return ChatBedrockConverse(
        model=settings.BEDROCK_MODEL_HAIKU,
        region_name=settings.AWS_REGION,
        temperature=0.1,
        max_tokens=1024,
    )


def get_sonnet() -> ChatBedrockConverse:
    """More capable model for complex reasoning (~$0.016/query)."""
    return ChatBedrockConverse(
        model=settings.BEDROCK_MODEL_SONNET,
        region_name=settings.AWS_REGION,
        temperature=0.2,
        max_tokens=2048,
    )
