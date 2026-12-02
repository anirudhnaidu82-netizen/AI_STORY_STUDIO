from pydantic import BaseModel


class OrderRequest(BaseModel):
    ordered_ids: list[int]
