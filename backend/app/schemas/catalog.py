from pydantic import BaseModel, ConfigDict

class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str

class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str
    description: str | None = None
    price: float
    stock: int
    category_id: int | None = None

class ProductListOut(BaseModel):
    items: list[ProductOut]
    total: int