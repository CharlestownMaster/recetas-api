import pymysql
from database import get_connection

categories_seed = [
    ("Pastas", "pastas"),
    ("Carnes y Aves", "carnes-y-aves"),
    ("Vegetariana", "vegetariana"),
    ("Ensaladas", "ensaladas"),
    ("Postres", "postres"),
    ("Rápidas", "rapidas"),
    ("Desayuno y Merienda", "desayuno-y-merienda"),
    ("Disco", "disco"),
    ("Horno", "horno"),
    ("Parrilla", "parrilla"),
]

units_seed= [
    ("gramo", "gr", "mass"),
    ("kilogramo", "kg", "mass"),
    ("mililitro", "ml", "volume"),
    ("litro", "l", "volume"),
    ("cucharada", "cda", "volume"),
    ("cucharadita", "cdita", "volume"),
    ("taza", "taza", "volume"),
    ("unidad", "un", "count"),
    ("diente", "diente", "count"),
    ("pizca", "pizca", "other"),
    ("a gusto", "ag", "other"),
]

def seed_database():
    conn = get_connection()
    if not conn:
        raise RuntimeError("No se pudo conectar a MySQL")
    
    #INSERT IGNORE hace que si el registro ya está y tiene una caondicion UNIQUE entonces la ignora
    sql_categories = """
        INSERT IGNORE INTO categories (name, slug) VALUES (%s, %s);
    """
    sql_units = """
        INSERT IGNORE INTO units (name, abbreviation, unit_type) VALUES (%s, %s, %s);
    """
    
    try:
        with conn.cursor() as cursor:
            #con executemany puedo pasar directamente una lista. si usara cursor.execute(), tendría que usar un bucle for
            cursor.executemany(sql_categories, categories_seed)
            cursor.executemany(sql_units, units_seed)
    
        conn.commit()
        print("Categorías y unidades cargadas con éxito")

        
    except pymysql.MySQLError:
        conn.rollback()
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    seed_database()           
        