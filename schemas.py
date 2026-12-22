from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal


class UserLogin(BaseModel):
    email: str = Field(..., min_length=5, max_length=100, example="charles@gmail.com")
    password_in: str = Field(..., min_length=8, max_length=100, example="123456789")
    
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, example="Charlestown")
    email: str = Field(..., min_length=5, max_length=100, example="charles@gmail.com")
    password_in: str = Field(..., min_length=8, max_length=100, example="123456789")

class UserDelete(BaseModel):
    email: str = Field(..., min_length=5, max_length=100, example="charles@gmail.com")
    password_in: str = Field(..., min_length=8, max_length=100, example="123456789")

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    user_id: int
    username: str
    email: str
    created_at: datetime

class RecipeIngredientsCreate(BaseModel):
    name: str = Field(...,min_length=1, max_length=80, examples=["Tomate"])
    unit_id: int | None = Field(default=None, gt=0, examples=[1])
    quantity: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places = 2, examples=[11.00])
    notes: str | None = Field(default=None, max_length=100, examples=["Preferiblemente usar oregano de San Carlos"])
    sort_order: int |None = Field(default=None, gt=0, examples=[1])
    
    
#con ingredients le paso un basemodel hijo para la validación.     
class RecipeCreate(BaseModel):
    category_ids: list[int] | None = Field(default_factory=list, examples=[[1,3]])
    title: str = Field(..., min_length=3, max_length=180, examples=["Huevos chabacanos"])
    description: str | None = Field(default=None, max_length=180, examples=["Huevos tirados así nomas sobre la sarten con tomate"])
    instructions: str = Field(..., min_length=5, examples=["1-encender la hornalla, 2-mirarse al espejo y luego agregar, etc"])
    prep_time: int | None = Field(default=None, gt=0, examples=[10])
    servings: int | None = Field(default=None, gt=0, examples=[4])
    ingredients: list[RecipeIngredientsCreate] = Field(default_factory=list)

class RecipeList(BaseModel):
    category_ids: list[int] | None = Field(default_factory=list, examples=[[1,3]])
    category_names: list[str] | None = Field(default_factory=list, examples=["Pastas", "Parrilla"])

class RecipeListIngredients(BaseModel):
    ingredient_names: list[str] | None = Field(default_factory=list, examples=["tomate", "queso"])    

class RecipeIngredientOut(BaseModel):
    #le pido a Pydantic que habilite la lectura de objetos con atributos(util para cuando use django)
    model_config = ConfigDict(from_attributes=True)
    #int | None indica que puede ser un entero o un None, luego = None indica que si viene vacío pasa un None por 
    #default. También se puede usasr el Field(default=None)
    id: int
    ingredient_id: int
    ingredient_name: str
    normalized_name: str | None = None
    unit_id: int | None = None
    unit_name: str | None = None
    unit_abbreviation: str | None = None
    quantity: Decimal | None = None
    notes: str | None = None
    sort_order: int
    
class IngredientsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    normalized_name: str | None = None
    
    
class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str  
    
class RecipeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    categories: list[CategoryOut] = Field(default_factory=list)
    title: str
    description: str | None = None
    instructions: str
    prep_time: int | None = None
    servings: int | None = None
    created_at: datetime
    updated_at: datetime
    ingredients: list[RecipeIngredientOut] = Field(default_factory=list)
    having_ingredients: list[RecipeIngredientOut] = Field(default_factory=list)
    missing_ingredients: list[RecipeIngredientOut] = Field(default_factory=list)
    
class RecipeListOut(BaseModel):
    count: int
    recipes: list[RecipeOut]
    

class CategoryListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    count: int
    categories: list[CategoryOut]

class UnitsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id :int
    abbreviation: str
    unit_type: str
    name: str

class IngredientsListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    count: int
    ingredients: list[IngredientsOut]

class UnitsListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    count: int
    units: list[UnitsOut]
