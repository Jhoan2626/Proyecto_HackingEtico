import sqlite3
import os

DB_NAME = "Data_NDRGLD.db"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

def get_db_connection():
    """
    Establece y retorna una conexión con la base de datos SQLite.
    Configura row_factory para acceder a las columnas por nombre.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Inicializa la base de datos creando la tabla 'usuarios' si no existe.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombres TEXT NOT NULL,
            apellidos TEXT NOT NULL,
            tipo_documento TEXT NOT NULL CHECK(tipo_documento IN ('Cédula de ciudadanía', 'Tarjeta de identidad', 'Cédula de extranjería')),
            numero_documento TEXT UNIQUE NOT NULL,
            fecha_nacimiento DATE NOT NULL,
            correo TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
            bono_descuento INTEGER DEFAULT NULL,
            codigo_bono TEXT DEFAULT NULL
        );
    """)

    conn.commit()
    conn.close()
    print(f"[INFO] Base de datos '{DB_NAME}' inicializada correctamente con la tabla 'usuarios'.")

if __name__ == "__main__":
    init_db()
