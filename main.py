from fastapi import FastAPI, status, HTTPException, Response, UploadFile, File, Depends
from crud import get_normalized_recipe_titles, get_user_by_id, get_user_by_email, new_user, delete_user, search_recipes_natural, normalize_text, create_recipe, modify_recipe, delete_recipe, get_all_recipes, get_all_ingredients, get_recipe_by_id, get_recipes_category, get_recipes_ingredient ,get_all_categories, get_all_units, get_category_by_id
from database import get_connection
from schemas import UserLogin, UserDelete, UserCreate, UserOut, RecipeCreate, RecipeOut, RecipeListOut, CategoryListOut, UnitsListOut, RecipeList, RecipeListIngredients, IngredientsListOut
import pymysql
from datetime import datetime
from security import verify_password, create_access_token, decode_access_token
from fastapi.middleware.cors import CORSMiddleware
import os
import io
import openpyxl


app = FastAPI(title="Proyect RecipesAPI", description= "API for family recipes", version="1.0.0")

#lo de abajo para que solo mi app de django pueda usarla
raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://127.0.0.1:8001,http://localhost:8001",
)
allowed_origins = [origin.strip().rstrip("/") for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/")
def read_root():
    return {"message": "¡Welcome to my Family proyect for recipes!"}

@app.get("/recipes/", response_model=RecipeListOut, summary="Get All Recipes")
def get_list_recipes():
    try:
        recipes = get_all_recipes()
        count = len(recipes)
        return {"count": count, "recipes": recipes}
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Error obtaining list of recipes: {exc}",
        )   


@app.get("/recipes/search/", response_model=RecipeListOut, summary="Natural Search Recipes")
def search_recipes_endpoint(q: str = ""):
    try:
        recipes = search_recipes_natural(q)
        return {"count": len(recipes), "recipes": recipes}
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching recipes: {exc}",
        )
        
                
@app.get("/recipes/{recipe_id}", response_model=RecipeOut, summary="Get a Recipe By ID")
def get_recipe(recipe_id: int):
    try:
        recipe = get_recipe_by_id(recipe_id)
        if not recipe:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Recipe not found id: {recipe_id}")

        return recipe
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Error obtaining recipe: {exc}",
        )
  
@app.post("/users/login/", summary="User Login")  
def user_login(user: UserLogin): 
    try:
        user_data = get_user_by_email(user.email)
        if user_data:
            verified = verify_password(user.password_in, user_data["password_hash"])
        if user_data and verified:
            access_token = create_access_token(data={"sub": str(user_data["id"]), "email": user_data["email"]})
            return {"access_token": access_token, 
                "token_type": "bearer", 
                "user_id": user_data["id"],
                "username": user_data["username"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
    except (RuntimeError, pymysql.MySQLError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="DB Error:" + str(exc)
        )
        
@app.get("/users/me/", response_model=UserOut, summary="Get Current User Info")
def get_current_user_info(usuario_id_token: int = Depends(decode_access_token)):
    try:
        user_data = get_user_by_id(usuario_id_token)
        if not user_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return {
            "user_id": user_data["id"],
            "username": user_data["username"],
            "email": user_data["email"],
            "created_at": user_data["created_at"],
        }
    except HTTPException:
        raise
    except (RuntimeError, pymysql.MySQLError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="DB Error:" + str(exc),
        )

       
@app.post("/users/", response_model=UserOut, summary="Create User")
def create_user(user: UserCreate):
    try:
        user_id = new_user(
            username=user.username,
            email=user.email,
            password_in=user.password_in
        )
    
        return {
            "user_id": user_id,
            "username": user.username,
            "email": user.email,
            "created_at": datetime.now() 
        }        
        
    except pymysql.IntegrityError as exc:
        # Código 1452 en MySQL = falla de FOREIGN KEY (ej. category_id o unit_id inexistente)
        code = exc.args[0] if exc.args else None
        if code == 1452:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Reference: check for user_id exists in DB.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Integrity conflict in MySQL: {exc}",
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating user: {exc}",
        )

@app.delete("/users/", summary="Delete User")
def del_user(user: UserDelete):
    try:
        user_id = delete_user(
            email=user.email,
            password_in=user.password_in  
        )    

        if not user_id:
            raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User not found out: {user.email}",
        )
        return {"message": f"¡User ID {user_id}: {user.email} deleted!"}

    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting user: {exc}",
        )        
    
    except pymysql.IntegrityError as exc:
        # Código 1452 en MySQL = falla de FOREIGN KEY (ej. category_id o unit_id inexistente)
        code = exc.args[0] if exc.args else None
        if code == 1452:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Reference: check for email exists in DB.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Integrity conflict in MySQL: {exc}",
        )

              
@app.put("/recipes/{recipe_id}",  response_model=RecipeOut, summary="Modify Recipe")
def put_recipe(recipe_id: int, mod_recipe: RecipeCreate,  usuario_id_token: int = Depends(decode_access_token)):
    try:
        #model dump convierte todo a modo python . de esta forma no hay que pasar a dict cada elemento
        updated = modify_recipe(recipe_id, mod_recipe.model_dump())
        if not updated:
            raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recipe not found id: {recipe_id}",
        )
        return updated
    
    except pymysql.IntegrityError as exc:
        # Código 1452 en MySQL = falla de FOREIGN KEY (ej. category_id o unit_id inexistente)
        code = exc.args[0] if exc.args else None
        if code == 1452:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Reference: check for category_id or unit_id exists in DB.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Integrity conflict in MySQL: {exc}",
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error modifying recipe: {exc}",
        )
        
@app.delete("/recipes/{recipe_id}", summary="Delete Recipe")
def delete_recipe_by_id(recipe_id: int, usuario_id_token: int = Depends(decode_access_token)):
    try:
        deleted = delete_recipe(recipe_id)
        
        if not deleted:
            raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recipe not found out: {recipe_id}",
        )
        else:
            return Response(status_code=status.HTTP_204_NO_CONTENT)

    except HTTPException:
        raise
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting recipe: {exc}",
        )        
    
    except pymysql.IntegrityError as exc:
        # Código 1452 en MySQL = falla de FOREIGN KEY (ej. category_id o unit_id inexistente)
        code = exc.args[0] if exc.args else None
        if code == 1452:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Reference: check for category_id or unit_id exists in DB.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Integrity conflict in MySQL: {exc}",
        )

              
@app.post("/recipes/", response_model=RecipeOut, summary="Create a New Recipe")
def post_recipe(new_recipe: RecipeCreate, usuario_id_token: int = Depends(decode_access_token)):
    try:
        #model dump convierte todo a modo python . de esta forma no hay que pasar a dict cada elemento
        return create_recipe(new_recipe.model_dump())
    
    except pymysql.IntegrityError as exc:
        # Código 1452 en MySQL = falla de FOREIGN KEY (ej. category_id o unit_id inexistente)
        code = exc.args[0] if exc.args else None
        if code == 1452:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Reference: check for category_id or unit_id exists in DB.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Integrity conflict in MySQL: {exc}",
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating recipe: {exc}",
        )
        
@app.post("/recipes/ingredient/", response_model=RecipeListOut, summary="Get Recipes by Ingredient")
def get_recipes_by_ingredient(recipe_list_ingredients: RecipeListIngredients):
    try:
        recipes = get_recipes_ingredient(recipe_list_ingredients.ingredient_names)
        count = len(recipes)
        return {"count": count, "recipes": recipes}
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Error obtaining list of recipes: {exc}",
        )   

@app.post("/recipes/category/", response_model=RecipeListOut, summary="Get Recipes by Category")
def get_recipes_by_category(recipe_list: RecipeList):
    try:
        recipes = get_recipes_category(category_ids = recipe_list.category_ids, category_names = recipe_list.category_names)
        count = len(recipes)
        return {"count": count, "recipes": recipes}
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"Error obtaining list of recipes: {exc}",
        )   

@app.get("/ingredients/", response_model=IngredientsListOut, summary="Get All Ingredients")
def get_list_ingredients():
    try:
        ingredients = get_all_ingredients()
        count = len(ingredients)
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obtaining list of ingredients: {exc}",
       )   
    return {"count": count, "ingredients": ingredients}

 
@app.get("/categories/", response_model=CategoryListOut, summary="Get All Categories")
def get_list_categories():
    try:
        categories = get_all_categories()
        count = len(categories)
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obtaining list of categories: {exc}",
       )   
    return {"count": count, "categories": categories}

@app.get("/units/", response_model=UnitsListOut, summary="Get All Units")
def get_list_units():
    try:
        units = get_all_units()
        count = len(units)
    except RuntimeError as exc:
        raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=str(exc),
        )
    except pymysql.MySQLError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error obtaining list of units: {exc}",
       )   
    return {"count": count, "units": units}


def _build_catalog_maps() -> tuple[dict[str, int], dict[str, int]]:
    categories_map: dict[str, int] = {}
    for cat in get_all_categories():
        if cat.get("name"):
            categories_map[normalize_text(cat["name"])] = cat["id"]
        if cat.get("slug"):
            categories_map[normalize_text(cat["slug"])] = cat["id"]

    units_map: dict[str, int] = {}
    for u in get_all_units():
        if u.get("name"):
            units_map[normalize_text(u["name"])] = u["id"]
        if u.get("abbreviation"):
            units_map[normalize_text(u["abbreviation"])] = u["id"]

    return categories_map, units_map


@app.post("/recipes/import-excel/", status_code=status.HTTP_200_OK, summary="Import Recipes from Excel")
async def import_recipes_excel(file: UploadFile = File(...), usuario_id_token: int = Depends(decode_access_token)):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Excel file must have .xlsx extension.",
        )

    try:
        content = await file.read()
        wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Excel file cannot be read: {exc}",
        )

    try:
        if "Recetas" not in wb.sheetnames or "Ingredientes" not in wb.sheetnames:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Excel must contain 'Recetas' e 'Ingredientes'.",
            )

        categories_map, units_map = _build_catalog_maps()
        ws_recetas = wb["Recetas"]
        ws_ing = wb["Ingredientes"]

        ingredients_by_key: dict[str, list[dict]] = {}
        warnings: list[str] = []

        for row_idx, row in enumerate(ws_ing.iter_rows(min_row=2, values_only=True), start=2):
            recipe_key, name, quantity, unit_raw, notes = (list(row) + [None] * 5)[:5]
            if not recipe_key and not name:
                continue
            if not recipe_key or not name:
                warnings.append(f"Ingredients row {row_idx}: recipe_key or name missing (skipped).")
                continue

            key = str(recipe_key).strip()
            unit_id = None
            if unit_raw:
                unit_id = units_map.get(normalize_text(str(unit_raw)))
                if unit_id is None:
                    warnings.append(f"Ingredients row {row_idx}: unity '{unit_raw}' not found (no unit).")

            qty_val = None
            if quantity not in (None, ""):
                try:
                    qty_val = float(quantity)
                except (ValueError, TypeError):
                    warnings.append(f"Ingredients row {row_idx}: quantity '{quantity}' invalid (kipped blank).")

            ingredients_by_key.setdefault(key, []).append({
                "name": str(name).strip(),
                "quantity": qty_val,
                "unit_id": unit_id,
                "notes": str(notes).strip() if notes else None,
                "sort_order": len(ingredients_by_key.get(key, [])) + 1,
            })

        payloads: list[dict] = []
        for row_idx, row in enumerate(ws_recetas.iter_rows(min_row=2, values_only=True), start=2):
            recipe_key, title, description, instructions, prep_time, servings, categories_raw = (
                list(row) + [None] * 7
            )[:7]

            if not recipe_key and not title:
                continue
            if not recipe_key or not title or not instructions:
                warnings.append(f"Recipe row {row_idx}: fields missing (skipped).")
                continue

            key = str(recipe_key).strip()
            category_ids: list[int] = []
            if categories_raw:
                for part in str(categories_raw).split(","):
                    cat_id = categories_map.get(normalize_text(part))
                    if cat_id and cat_id not in category_ids:
                        category_ids.append(cat_id)
                    elif part.strip():
                        warnings.append(f"Recipe row {row_idx}: categories '{part.strip()}' not found.")

            prep_val = int(prep_time) if prep_time not in (None, "") else None
            serv_val = int(servings) if servings not in (None, "") else None

            payloads.append({
                "title": str(title).strip(),
                "description": str(description).strip() if description else None,
                "instructions": str(instructions).strip(),
                "prep_time": prep_val,
                "servings": serv_val,
                "category_ids": category_ids,
                "ingredients": ingredients_by_key.get(key, []),
            })
    finally:
        wb.close()

    existing_titles = get_normalized_recipe_titles()
    seen_titles: set[str] = set()
    imported_count = 0
    skipped_duplicates = 0
    errors: list[str] = []

    for item in payloads:
        norm_title = normalize_text(item["title"])

        if norm_title in seen_titles:
            skipped_duplicates += 1
            warnings.append(f"Recipe '{item['title']}': duplicated.")
            continue

        if norm_title in existing_titles:
            skipped_duplicates += 1
            warnings.append(f"Recipe '{item['title']}': allready exists.")
            continue

        try:
            create_recipe(item)
            seen_titles.add(norm_title)
            existing_titles.add(norm_title)
            imported_count += 1
        except Exception as exc:
            errors.append(f"'{item['title']}': {exc}")

    return {
        "total": len(payloads),
        "imported": imported_count,
        "skipped_duplicates": skipped_duplicates,
        "warnings": warnings,
        "errors": errors,
    }