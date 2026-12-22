from database import get_connection
import pymysql
import re
import unicodedata
from security import pwd_context, get_password_hash, verify_password


def get_user_by_email(email: str) -> dict | None:
    sql = """
        SELECT id, username, email, password_hash, created_at
    """
    conn = get_connection()
    if not conn:
                print("Can't connect to MySQL")
                raise RuntimeError("Can't connect to MySQL")
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql + " FROM users WHERE email = %s", (email, ))
            return cursor.fetchone()
        
    finally:
        conn.close()
        
def get_user_by_id(user_id: int) -> dict | None:
    sql = """
        SELECT id, username, email, password_hash, created_at
        FROM users
        WHERE id = %s
    """
    conn = get_connection()
    if not conn:
        raise RuntimeError("Can't connect to MySQL")
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (user_id,))
            return cursor.fetchone()
    finally:
        conn.close()
        
def new_user(username: str, email: str, password_in: str) -> int | None:
    password_hash = get_password_hash(password_in)
    conn = get_connection()
    if not conn:
            print("Can't connect to MySQL")
            raise RuntimeError("Can't connect to MySQL")
    sql = """
        INSERT INTO users (username, email, password_hash
        ) VALUES (%s, %s, %s);
    """    
        
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (username, email, password_hash))
        
            conn.commit()
        return cursor.lastrowid
        
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def delete_user(email: str, password_in: str) -> bool:
    conn = get_connection()
    if not conn:
            print("Can't connect to MySQL")
            raise RuntimeError("Can't connect to MySQL")    
    sql_delete="""
        DELETE FROM users WHERE id = %s
    """
    sql_get_id="""
        SELECT id, password_hash FROM users WHERE email = %s
    """
    try:
        with conn.cursor() as cursor:
                cursor.execute(sql_get_id, (email,))
                user = cursor.fetchone()

                if not user:
                    print("User not found or wrong credentials.")
                    return False
                
                user_id = user["id"]         
                print(f"User found with ID: {user_id}")

                if verify_password(password_in, user["password_hash"]):
                    cursor.execute(sql_delete, (user_id,))
                    conn.commit()
                    return user_id
                else:
                    print("Incorrect password.")
                    return False
    finally:
        conn.close()
    
exceptions = {
    "nispero": "nispero",
    "cuscus": "cuscus",
    "humus": "humus",
    "anis": "anis",
    "maiz": "maiz",
}

def singularize(word: str) -> str:
    if word in exceptions:
        return exceptions[word]

    if len(word) <= 3:
        return word

    if word.endswith("ces") and len(word) > 4:
        return word[:-3] + "z"

    if word.endswith("es") and len(word) > 4 and word[-3] not in "aeiou":
        return word[:-2]

    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]

    return word


def normalize_text(text: str) -> str:
    text = text.strip().lower()
    without_accents = "".join(
        ch for ch in unicodedata.normalize("NFD", text)
        if unicodedata.category(ch) != "Mn"
    )
    cleaned = re.sub(r"\s+", " ", without_accents)
    if not cleaned:
        return ""

    words = cleaned.split(" ")
    words[-1] = singularize(words[-1])
    return " ".join(words)


def get_all_recipes() -> list[dict]:
    conn = get_connection()
    if not conn:
        print("Can't connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")
    
    sql = """
        SELECT
        r.id AS id,
        r.title,
        r.description,
        r.prep_time,
        r.servings,
        r.instructions,
        r.created_at,
        r.updated_at
        FROM recipes r

        ORDER BY r.id DESC;    
    """
    sql_categories = """
        SELECT c.id, c.name, c.slug
        FROM recipe_categories rc
        INNER JOIN categories c ON rc.category_id = c.id
        WHERE rc.recipe_id = %s
        ORDER BY c.name ASC;
    """
    
    try:    
        with conn.cursor() as cursor:
            cursor.execute(sql)    
            rows = cursor.fetchall()
            #en schemas recipes out necesita la list de ingredientes, asi que le agregamos la lista vacia
            for row in rows:
                row["ingredients"] = []
                recipe_id = row["id"]
                cursor.execute(sql_categories, (recipe_id,))

                row["categories"] = cursor.fetchall()    
            
            
            return rows
        
    finally:
        conn.close()
    
def get_recipe_by_id(recipe_id: int) -> dict | None:
    conn = get_connection()
    if not conn:
        print("Can't connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")        
        
    sql_recipe = """
        SELECT
        r.id,
        r.title,
        r.description,
        r.instructions,
        r.prep_time,
        r.servings,
        r.created_at,
        r.updated_at
        FROM recipes r
        WHERE r.id = %s
    """
    sql_categories = """
        SELECT c.id, c.name, c.slug
        FROM recipe_categories rc
        INNER JOIN categories c ON rc.category_id = c.id
        WHERE rc.recipe_id = %s
        ORDER BY c.name ASC;
    """
    
    sql_ingredients = """
        SELECT
        ri.id,
        ri.ingredient_id,
        i.name AS ingredient_name,
        ri.quantity,
        ri.unit_id,
        u.name AS unit_name,
        i.normalized_name AS normalized_name,
        u.abbreviation AS unit_abbreviation,
        ri.notes,
        ri.sort_order
        FROM recipe_ingredients ri
        INNER JOIN ingredients i ON ri.ingredient_id = i.id
        LEFT JOIN units u ON ri.unit_id = u.id
        WHERE ri.recipe_id = %s
        ORDER BY ri.sort_order ASC, ri.id ASC
    """
    
    try:    
        with conn.cursor() as cursor:
            cursor.execute(sql_recipe, (recipe_id,))
            recipe = cursor.fetchone()
              
            if not recipe:
                return None  
            
            cursor.execute(sql_categories, (recipe_id,))
            recipe["categories"] = cursor.fetchall()
            
            cursor.execute(sql_ingredients, (recipe_id,))
            recipe["ingredients"] = cursor.fetchall()
            return recipe
        
    finally:
        conn.close()
        
def capitalize(text:str):
    raw_name = text.strip()
    if raw_name:
        capitalized_name = raw_name.capitalize()
        return capitalized_name
    else:
        return None

    
def create_recipe(data:dict) -> dict:
    conn = get_connection()
    if not conn:
        print("Fails to connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")        
        
    sql_insert_recipe = """
        INSERT INTO recipes(
            title, description, instructions, prep_time, servings
        ) VALUES (%s, %s, %s, %s, %s);
    """
    sql_insert_ingredient = """
        INSERT INTO ingredients(
            name, normalized_name
        ) VALUES (%s, %s)
    """
    
    sql_insert_ri = """
        INSERT INTO recipe_ingredients(
            recipe_id, ingredient_id, unit_id, quantity, notes, sort_order
        ) VALUES (%s, %s, %s, %s, %s, %s);
    """
    
    sql_select_ingredient = """
        SELECT id FROM ingredients WHERE normalized_name = %s;
    """
    
    sql_insert_rc = """
        INSERT IGNORE INTO recipe_categories (
            recipe_id, category_id
        )VALUES(%s, %s);
    """
    
    try:    
        with conn.cursor() as cursor:
            cursor.execute(sql_insert_recipe, (
                data["title"].strip(),
                data.get("description"),
                data["instructions"].strip(),
                data.get("prep_time"),
                data.get("servings"),
                ),
            )
            recipe_id = cursor.lastrowid   
            
            #itero con un bucle for en categoty_ids, dict.fromkeys me crea un diccionario de claves sin repetir, en orden
            for cat_id in dict.fromkeys(data.get("category_ids", [])):
                cursor.execute(sql_insert_rc,(recipe_id, cat_id))
            
            for idx, item in enumerate(data.get("ingredients",[]), start = 1):
                name_ingredient = item["name"].strip()
                name_capital = capitalize(name_ingredient)
                name_norm = normalize_text(name_ingredient)
    
                cursor.execute(sql_select_ingredient, (name_norm,))
                #obtengo un diccionario de un elemento (los ingredientes son unicos), que tiene toda la info 
                existing = cursor.fetchone()
                
                if existing:
                    ingredient_id = existing["id"]
                else:
                    cursor.execute(sql_insert_ingredient, (name_capital, name_norm))
                    ingredient_id = cursor.lastrowid
                
                cursor.execute(sql_insert_ri, (
                    recipe_id,
                    ingredient_id,
                    item.get("unit_id"),
                    item.get("quantity"),
                    item.get("notes"),
                    item.get("sort_order") or idx,),
                )
        conn.commit()
        return get_recipe_by_id(recipe_id)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
        
def get_normalized_recipe_titles() -> set[str]:
    conn = get_connection()
    if not conn:
        print("Can't connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")

    sql = "SELECT title FROM recipes;"
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            rows = cursor.fetchall()
            return {
                normalize_text(row["title"])
                for row in rows
                if row.get("title") and normalize_text(row["title"])
            }
    finally:
        conn.close()
        
def _split_terms(values: list[str] | None) -> list[str]:
    if not values:
        return []
    terms: list[str] = []
    for term in values:
        for part in term.split(","):
            cleaned = normalize_text(part)
            if cleaned and cleaned not in terms:
                terms.append(cleaned)
    return terms

def get_recipes_category(category_ids: list[int] | None = None, category_names: list[str] | None = None) -> list[dict]:
    conn = get_connection()
    if not conn:
            print("Fails to connect to MySQL")
            raise RuntimeError("Can't connect to MySQL")    
    
    sql = """
        SELECT DISTINCT
            r.id,
            r.title,
            r.description,
            r.instructions,
            r.prep_time,
            r.servings,
            r.created_at,
            r.updated_at
        FROM recipes r
    """
    #creo las listas que voy a usar luego para llenar con info
    joins: list[str] = []
    or_conditions: list[str] = []
    params: list = []

    #limpio las ids o terms. en split terms uso la funcion anterior y limpia las palabras
    clean_ids = list(dict.fromkeys(category_ids or []))
    clean_terms = _split_terms(category_names)

    #joined_rc sirve para controlar si se hizo o no un join
    joined_rc = False
    
    if clean_ids or clean_terms:
        #hago join entre categoria receta y la receta, de esta forma tengo una receta junto con sus categorias
        joins.append("INNER JOIN recipe_categories rc ON r.id = rc.recipe_id")
        joined_rc = True

    if clean_ids:
        placeholders = ", ".join(["%s"] * len(clean_ids))
        or_conditions.append(f"rc.category_id IN ({placeholders})")
        #extend genera una lista  con los ids y los agrega. si usara append me agrega una lista, en otro caso podría generarme una 
        # lista dentro de otra lista
        params.extend(clean_ids)

    if clean_terms:
        if joined_rc:
            #hago join entre categoria y receta categoria, de esta forma tengo un categoria con el id de las recetas
            joins.append("INNER JOIN categories c ON rc.category_id = c.id")
        term_clauses: list[str] = []
        
        for term in clean_terms:
            #reemplazo los espacios de desayuno y merienda por desayuno-y-merienda
            # por cada termino que lo comparo 3 veces, agrego 3 placeholdes y 3 params
            slug_candidate = term.replace(" ", "-")
            #
            term_clauses.append(
                "(c.slug = %s OR c.slug LIKE %s OR LOWER(c.name) LIKE %s)"
            )
            params.extend([
                slug_candidate,
                f"%{slug_candidate}%",
                f"%{term}%",
            ])
        #el OR solo aparece si hay mas de un término, es parte de la magia de python, aca habrian 3 condiciones dentro de un termino
        or_conditions.append("(" + " OR ".join(term_clauses) + ")")

    if joins:
        #a continuación hay 2 espacios, el primero es separación inicial, el segundo es lo que le decimos que use entre cada union
        sql += " " + " ".join(joins)
        
        #acá habria se repetiria las 3 condiciones por cada termino. on conditions tiene una lista de 
        # (c.slug = %s OR c.slug LIKE %s OR LOWER(c.name) LIKE %s) que se une a un OR si hay tb busqueda por ids
    if or_conditions:
        sql += " WHERE " + " OR ".join(or_conditions)

    sql += " ORDER BY r.id DESC;"

    sql_categories = """
        SELECT c.id, c.name, c.slug
        FROM recipe_categories rc
        INNER JOIN categories c ON rc.category_id = c.id
        WHERE rc.recipe_id = %s
        ORDER BY c.name ASC;
    """
    #hasta acá basicamento agregué a recipes el category_id (desde recipe category), luego categorias con sus nombres (desde categorias) 
    #agregado un WHERE comparando el term con el slug, usando un like y %term% (para buscar palabra sola) y un lower por las dudas
    #de esta forma si se busca desayunos y meriandas tal vez no encuentre nada, pero si busca desayuno solo si, y merienda solo si
    
    try:
        with conn.cursor() as cursor:
            #hay que pasar una tupla asi que convertimos la lista en una tupla
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()
            for row in rows:
                row["ingredients"] = []
                cursor.execute(sql_categories, (row["id"],))
                row["categories"] = cursor.fetchall()
            return rows
    finally:
        conn.close()
    
def get_all_categories() -> list[dict]:
    conn = get_connection()
    if not conn:
        raise RuntimeError("Can't connect to MySQL")

    sql = """
        SELECT id, name, slug
        FROM categories
        ORDER BY name ASC;
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()
    finally:
        conn.close()


def get_category_by_id(category_id: int) -> dict | None:
    conn = get_connection()
    if not conn:
        raise RuntimeError("Can't connect to MySQL")

    sql = """
        SELECT id, name, slug
        FROM categories
        WHERE id = %s;
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, (category_id,))
            return cursor.fetchone()
    finally:
        conn.close()


def get_all_units() -> list[dict]:
    conn = get_connection()
    if not conn:
        raise RuntimeError("Can't connect to MySQL")

    sql = """
        SELECT id, name, abbreviation, unit_type
        FROM units
        ORDER BY unit_type ASC, name ASC;
    """
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()
    finally:
        conn.close()   
         
def get_all_ingredients() -> list[dict]:
    conn = get_connection()
    if not conn:
        raise RuntimeError("Can't connect to MySQL")

    sql = """
        SELECT DISTINCT
            id, 
            name, 
            normalized_name
        FROM ingredients
        ORDER BY name ASC;
    """
    
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            return cursor.fetchall()
    finally:
        conn.close()  
            
def get_recipes_ingredient(ingredients_name: list[str] | None = None) -> list[dict]:
    conn = get_connection()
    if not conn:
            print("Fails to connect to MySQL")
            raise RuntimeError("Can't connect to MySQL")
        
    sql = """
        SELECT
            r.id,
            r.title,
            r.description,
            r.instructions,  
            r.prep_time,
            r.servings,
            r.created_at,
            r.updated_at
        FROM recipes r
        INNER JOIN recipe_ingredients ri ON ri.recipe_id = r.id
        INNER JOIN ingredients i ON ri.ingredient_id = i.id   
    """    

    or_conditions: list[str] = []
    params: list = []
    #split terms ya separa por espacios, coma, singulariza y pone en minusc
    clean_terms = _split_terms(ingredients_name)
    count = len(clean_terms)
    
    if clean_terms:
        term_clauses: list[str] = []
        
        for term in clean_terms:
            term_clauses.append(
                "(i.normalized_name = %s OR LOWER(i.name) LIKE %s)"
            )
            params.extend([
                term,
                f"%{term.lower()}%",
            ])
            
        or_conditions.append("(" + " OR ".join(term_clauses) + ")")
        sql += " WHERE " + " OR ".join(or_conditions)

        
    sql += """
        GROUP BY 
            r.id,
            r.title,
            r.description,
            r.instructions,  
            r.prep_time,
            r.servings,
            r.created_at,
            r.updated_at    
    """
    if count > 0:
        params.append(count)    
        sql += " HAVING COUNT(DISTINCT ri.ingredient_id) >= %s"            
    
    sql += " ORDER BY r.id DESC;"

    sql_ingredients = """
        SELECT
            ri.id,
            ri.ingredient_id,
            i.name AS ingredient_name,
            i.normalized_name AS normalized_name,
            ri.quantity,
            ri.unit_id,
            u.name AS unit_name,
            u.abbreviation AS unit_abbreviation,
            ri.notes,
            ri.sort_order
        FROM recipe_ingredients ri
        INNER JOIN ingredients i ON ri.ingredient_id = i.id
        LEFT JOIN units u ON ri.unit_id = u.id
        WHERE ri.recipe_id = %s
        ORDER BY i.name ASC;
    """

    try:
        with conn.cursor() as cursor:
            #hay que pasar una tupla asi que convertimos la lista en una tupla
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()
            #ahora de cada row["id"](o sea cada fila de receta) le paso el id para traer los ingredientes
            
            for row in rows:
                row["categories"] = []
                cursor.execute(sql_ingredients, (row["id"],))
                row["ingredients"]= cursor.fetchall()
                ingredients = row["ingredients"]
                having = []
                missing = []
                for ing in ingredients:
                    matches = any(term == ing.get("normalized_name") or term in (ing.get("ingredient_name") or "").lower() for term in clean_terms or [])
                    having.append(ing) if matches else missing.append(ing)
                row["missing_ingredients"] = missing
                row["having_ingredients"] = having    
            return rows
        
    finally:
        conn.close()

def delete_recipe(recipe_id: int):
    conn = get_connection()
    if not conn:
        print("Fails to connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")  
    
    sql_delete_recipe = """
        DELETE FROM recipes
        WHERE id = %s;
    """
    try:    
        with conn.cursor() as cursor:
            cursor.execute(sql_delete_recipe, (recipe_id,))
            if cursor.rowcount == 0:
                conn.rollback()
                return False
            conn.commit()    
            return True
    except Exception:
        conn.rollback()
        raise
    finally:
        
        conn.close()
        
def modify_recipe(recipe_id: int, data:dict) -> dict | None:
    conn = get_connection()
    if not conn:
        print("Fails to connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")        
        
    sql_modify_recipe = """
        UPDATE recipes
            SET title = %s, description = %s, instructions = %s, prep_time = %s, servings = %s
            WHERE id = %s;
    """ 
    #para agregarlo si el ing no se encuentra
    
    sql_insert_ingredient = """
        INSERT INTO ingredients(
            name, normalized_name
        ) VALUES (%s, %s)
    """
    
    #hay q eliminar todo el ri del recipe y crearlos de nuevo
    sql_delete_ri = """
        DELETE FROM recipe_ingredients
        WHERE recipe_id = %s   
        
    """
    
    sql_insert_ri = """ 
        INSERT INTO recipe_ingredients(
            recipe_id, ingredient_id, unit_id, quantity, notes, sort_order
        ) VALUES (%s, %s, %s, %s, %s, %s)
    """
    
    # este me sirve para comparar los ing nuevos si es q hay
    sql_select_ingredient = """
        SELECT id FROM ingredients WHERE normalized_name = %s;
    """
    
    sql_delete_rc = """
        DELETE FROM recipe_categories
        WHERE recipe_id = %s
        """
    
    sql_insert_rc = """
        INSERT IGNORE INTO recipe_categories (
            recipe_id, category_id
        )VALUES(%s, %s);
    """
    
    try:    
        with conn.cursor() as cursor:
            cursor.execute(sql_modify_recipe, (
                data["title"].strip(),
                data.get("description"),
                data["instructions"].strip(),
                data.get("prep_time"),
                data.get("servings"),
                recipe_id,
                ),
            )
            if cursor.rowcount == 0:
                cursor.execute("SELECT id FROM recipes WHERE id = %s", (recipe_id, ))
                if not cursor.fetchone():
                    return None
            
            #elimino las categorias asociadas en recipe_Categories
            cursor.execute(sql_delete_rc,(recipe_id,))
            
            #itero con un bucle for en categoty_ids, dict.fromkeys me crea un diccionario de claves sin repetir, en orden
            for cat_id in dict.fromkeys(data.get("category_ids", [])):
                cursor.execute(sql_insert_rc,(recipe_id, cat_id))
            
            #elimino las lineas de ri asociadas a recipe_id
            cursor.execute(sql_delete_ri,(recipe_id,))     
                
            for idx, item in enumerate(data.get("ingredients",[]), start = 1):
                name_ingredient = item["name"].strip()
                if not name_ingredient:
                    continue
                name_capital = capitalize(name_ingredient)
                name_norm = normalize_text(name_ingredient)
    
                cursor.execute(sql_select_ingredient, (name_norm,))
                #obtengo un diccionario de un elemento (los ingredientes son unicos), que tiene toda la info 
                existing = cursor.fetchone()
                
                if existing:
                    ingredient_id = existing["id"]
                else:
                    cursor.execute(sql_insert_ingredient, (name_capital, name_norm))
                    ingredient_id = cursor.lastrowid
                
                cursor.execute(sql_insert_ri, (
                    recipe_id,
                    ingredient_id,
                    item.get("unit_id"),
                    item.get("quantity"),
                    item.get("notes"),
                    item.get("sort_order") or idx,),
                )
        conn.commit()
        return get_recipe_by_id(recipe_id)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

_STOPWORDS = {"de", "del", "la", "el", "los", "las", "con", "sin", "y", "e", "o", "u", "a", "en", "para", "por", "un", "una"}

def search_recipes_natural(query: str | None = None) -> list[dict]:
    conn = get_connection()
    if not conn:
        print("Can't connect to MySQL")
        raise RuntimeError("Can't connect to MySQL")

    raw_terms = _split_terms([query]) if query and query.strip() else []
    terms = [t for t in raw_terms if t not in _STOPWORDS] or raw_terms

    sql = """
        SELECT DISTINCT
            r.id,
            r.title,
            r.description,
            r.instructions,
            r.prep_time,
            r.servings,
            r.created_at,
            r.updated_at
        FROM recipes r
        LEFT JOIN recipe_categories rc ON rc.recipe_id = r.id
        LEFT JOIN categories c ON rc.category_id = c.id
        LEFT JOIN recipe_ingredients ri ON ri.recipe_id = r.id
        LEFT JOIN ingredients i ON ri.ingredient_id = i.id
    """

    params: list = []
    if terms:
        term_blocks: list[str] = []
        for term in terms:
            slug_like = f"%{term.replace(' ', '-')}%"
            like_term = f"%{term}%"
            term_blocks.append(
                """(
                    LOWER(r.title) LIKE %s
                    OR LOWER(COALESCE(r.description, '')) LIKE %s
                    OR LOWER(COALESCE(c.name, '')) LIKE %s
                    OR LOWER(COALESCE(c.slug, '')) LIKE %s
                    OR i.normalized_name = %s
                    OR LOWER(COALESCE(i.name, '')) LIKE %s
                )"""
            )
            params.extend([like_term, like_term, like_term, slug_like, term, like_term])

        sql += " WHERE " + " OR ".join(term_blocks)

    sql += " ORDER BY r.id DESC;"

    sql_categories = """
        SELECT c.id, c.name, c.slug
        FROM recipe_categories rc
        INNER JOIN categories c ON rc.category_id = c.id
        WHERE rc.recipe_id = %s
        ORDER BY c.name ASC;
    """

    sql_ingredients = """
        SELECT
            ri.id,
            ri.ingredient_id,
            i.name AS ingredient_name,
            i.normalized_name AS normalized_name,
            ri.quantity,
            ri.unit_id,
            u.name AS unit_name,
            u.abbreviation AS unit_abbreviation,
            ri.notes,
            ri.sort_order
        FROM recipe_ingredients ri
        INNER JOIN ingredients i ON ri.ingredient_id = i.id
        LEFT JOIN units u ON ri.unit_id = u.id
        WHERE ri.recipe_id = %s
        ORDER BY ri.sort_order ASC, ri.id ASC;
    """

    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()

            for row in rows:
                recipe_id = row["id"]
                cursor.execute(sql_categories, (recipe_id,))
                row["categories"] = cursor.fetchall()

                cursor.execute(sql_ingredients, (recipe_id,))
                ingredients = cursor.fetchall()
                row["ingredients"] = ingredients

                having = []
                missing = []
                for ing in ingredients:
                    ing_norm = (ing.get("normalized_name") or "").lower()
                    ing_name = (ing.get("ingredient_name") or "").lower()
                    matches = any(t == ing_norm or t in ing_name for t in terms)
                    having.append(ing) if matches else missing.append(ing)

                row["having_ingredients"] = having
                row["missing_ingredients"] = missing

            return rows
    finally:
        conn.close()
        
        
#if __name__ == "__main__":
    #new_user("testuser", "testmail@example.com", "testpassword")