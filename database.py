import os
import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")  # DBngin sin contraseña por defecto
DB_NAME = os.getenv("DB_NAME")
DB_PORT = int(os.getenv("DB_PORT", 3306))

def create_db():
    #Se conecta al servidor MySQL sin DB seleccionada y la crea si no existe
    try:
        # Conexión inicial sin 'database'
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT,
            autocommit=True,
        )
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`;")
        conn.close()
    except pymysql.MySQLError as e:
        print(f"Error verify/create DB '{DB_NAME}': {e}")
        
def get_connection():
    #autocommit tiene que ser falso en este caso, ya que voy a tener muchas cosas concatenadas
    # y no quiero que guarde cosas si no está todo completo
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            port=DB_PORT,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False, 
        )
        return conn
    except pymysql.MySQLError as e:
        print(f"Error connection to DB {DB_NAME}: {e}")
        return None



def init_db():
    conn = get_connection()
    if not conn:
        print("No connection with DB")
        return
    
    try:
        with conn.cursor() as cursor:
            #primary key combinada, sirve para evitar duplicados. no tiene id propia como primary key. 
            #muy usado en tablas intermedias. En este caso esta tabla intermedia me sirve para conectar many to many

            
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS users(
                    id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(80) NOT NULL UNIQUE,
                    email VARCHAR(120) NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB;
                """
            )    
            print("Tabla users creada/verificada con éxito")                
            
            
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS categories(
                    id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(80) NOT NULL UNIQUE,
                    slug VARCHAR(80) NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB;
                """
            )
            print("Tabla categories creada/verificada con éxito")
            

            
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS ingredients(
                    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(80) NOT NULL UNIQUE,
                    normalized_name VARCHAR(80) NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )ENGINE=InnoDB;             
                """)
            print("Tabla ingredients creada/verificada con éxito")
            
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS units(
                    id SMALLINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(40) NOT NULL UNIQUE,
                    abbreviation VARCHAR(40) NOT NULL UNIQUE,
                    unit_type ENUM('mass', 'volume', 'count', 'other') NOT NULL DEFAULT 'other'
                )ENGINE=InnoDB;             
                """)
            print("Tabla units creada/verificada con éxito")
            
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS recipes(
                    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(180) NOT NULL,
                    description TEXT NULL,
                    instructions LONGTEXT NOT NULL,
                    prep_time INT UNSIGNED NULL,
                    servings SMALLINT UNSIGNED NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_recipes_title (title),
                    INDEX idx_recipes_prep_time (prep_time)
                )ENGINE=InnoDB;             
                """)
            print("Tabla recipes creada/verificada con éxito")
            
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS recipe_categories(
                recipe_id INT UNSIGNED NOT NULL,
                category_id SMALLINT UNSIGNED NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (recipe_id, category_id),
                CONSTRAINT fk_rc_recipe
                    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,
                CONSTRAINT fk_rc_category
                    FOREIGN KEY (category_id) REFERENCES categories(id)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE
                )ENGINE=InnoDB;
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS recipe_ingredients(
                    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    recipe_id INT UNSIGNED NOT NULL,
                    ingredient_id INT UNSIGNED NOT NULL,
                    unit_id SMALLINT UNSIGNED NULL,
                    quantity DECIMAL(8, 2) UNSIGNED NULL,
                    notes VARCHAR(100) NULL,
                    sort_order INT UNSIGNED NOT NULL DEFAULT 1,
                    CONSTRAINT fk_ri_recipe
                        FOREIGN KEY (recipe_id) REFERENCES recipes(id)
                        ON DELETE CASCADE
                        ON UPDATE CASCADE,
                    CONSTRAINT fk_ri_ingredients
                        FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
                        ON DELETE RESTRICT
                        ON UPDATE CASCADE,
                    CONSTRAINT fk_ri_unit
                        FOREIGN KEY (unit_id) REFERENCES units(id)
                        ON DELETE RESTRICT
                        ON UPDATE CASCADE,
                    UNIQUE KEY uq_recipe_ingredient_order (recipe_id, ingredient_id, sort_order)
                )ENGINE=InnoDB;
                """)
            print("Tabla recipe_ingredients creada/verificada con éxito")
        conn.commit()
    except pymysql.MySQLError as e:
        conn.rollback()
        print(f"Error al crear tablas: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    create_db()
    init_db()
    print("Base de datos iniciada exitosamente")        