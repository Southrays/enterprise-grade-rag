from pydantic import BaseModel


class UsageSummary(BaseModel):
    monthly_token_limit: int
    monthly_tokens_used: int
    remaining_tokens: int
    usage_percentage: float