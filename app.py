import sqlite3
import os
from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from database import init_db, get_db_connection

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "super_secret_key_ndrgld_2026")

# Inicialización automática de la base de datos Data_NDRGLD.db
init_db()

def get_request_data():
    """
    Obtiene los datos recibidos tanto en formato JSON como en Form Data.
    """
    if request.is_json:
        return request.get_json() or {}
    return request.form.to_dict() or {}

# ==========================================================
# RUTAS DE ACCESO (FRONTEND & BACKEND)
# ==========================================================
@app.route("/")
def index():
    if "user_id" in session:
        return render_template("login.html") # o vista logueada
    return redirect(url_for("login"))

# ==========================================================
# 1. RUTA DE REGISTRO (/register)
# ==========================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    data = get_request_data()

    # Recibir campos
    nombres = data.get("nombres", "").strip()
    apellidos = data.get("apellidos", "").strip()
    tipo_documento = data.get("tipo_documento", "").strip()
    numero_documento = data.get("numero_documento", "").strip()
    fecha_nacimiento = data.get("fecha_nacimiento", "").strip()
    correo = data.get("correo", "").strip().lower()
    password = data.get("password", "")
    validacion_password = data.get("validacion_password", "")

    # Validación de obligatoriedad
    if not all([nombres, apellidos, tipo_documento, numero_documento, fecha_nacimiento, correo, password, validacion_password]):
        return jsonify({
            "status": "error",
            "message": "Todos los campos son obligatorios."
        }), 400

    # Validación de tipos de documento válidos
    tipos_permitidos = ['Cédula de ciudadanía', 'Tarjeta de identidad', 'Cédula de extranjería']
    if tipo_documento not in tipos_permitidos:
        return jsonify({
            "status": "error",
            "message": f"Tipo de documento inválido. Debe ser uno de: {', '.join(tipos_permitidos)}"
        }), 400

    # Validar coincidencia de contraseñas
    if password != validacion_password:
        return jsonify({
            "status": "error",
            "message": "Las contraseñas no coinciden."
        }), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Validación backend / SQL de duplicados (correo y número de documento)
        cursor.execute(
            "SELECT correo, numero_documento FROM usuarios WHERE correo = ? OR numero_documento = ?",
            (correo, numero_documento)
        )
        existente = cursor.fetchone()

        if existente:
            if existente["correo"] == correo:
                return jsonify({
                    "status": "error",
                    "message": "El correo electrónico ya se encuentra registrado."
                }), 409
            if existente["numero_documento"] == numero_documento:
                return jsonify({
                    "status": "error",
                    "message": "El número de documento ya se encuentra registrado."
                }), 409

        # Inserción con la contraseña en texto plano en Data_NDRGLD.db
        cursor.execute("""
            INSERT INTO usuarios (
                nombres,
                apellidos,
                tipo_documento,
                numero_documento,
                fecha_nacimiento,
                correo,
                password
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            nombres,
            apellidos,
            tipo_documento,
            numero_documento,
            fecha_nacimiento,
            correo,
            password
        ))

        conn.commit()
        nuevo_id = cursor.lastrowid

        return jsonify({
            "status": "success",
            "message": "Usuario registrado exitosamente en la base de datos Data_NDRGLD.db.",
            "usuario": {
                "id": nuevo_id,
                "nombres": nombres,
                "apellidos": apellidos,
                "tipo_documento": tipo_documento,
                "numero_documento": numero_documento,
                "correo": correo
            }
        }), 201

    except sqlite3.IntegrityError as e:
        if conn:
            conn.rollback()
        return jsonify({
            "status": "error",
            "message": f"Error de integridad en la base de datos: {str(e)}"
        }), 409
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({
            "status": "error",
            "message": f"Error interno del servidor: {str(e)}"
        }), 500
    finally:
        if conn:
            conn.close()

# ==========================================================
# 2. RUTA DE LOGIN (/login)
# ==========================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    data = get_request_data()

    correo = data.get("correo", "").strip().lower()
    password = data.get("password", "")

    # Validación de campos requeridos
    if not correo or not password:
        return jsonify({
            "status": "error",
            "message": "El correo y la contraseña son requeridos."
        }), 400

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Consulta para buscar al usuario por correo
        cursor.execute("""
            SELECT id, nombres, apellidos, tipo_documento, numero_documento, correo, password, bono_descuento, codigo_bono
            FROM usuarios 
            WHERE correo = ?
        """, (correo,))
        usuario = cursor.fetchone()

        # Validación si el correo existe
        if not usuario:
            return jsonify({
                "status": "error",
                "message": "El correo electrónico no se encuentra registrado."
            }), 404

        # Comparación directa de contraseñas en texto plano
        if usuario["password"] != password:
            return jsonify({
                "status": "error",
                "message": "Contraseña incorrecta."
            }), 401

        # Inicio de sesión con Flask Session
        session.clear()
        session["user_id"] = usuario["id"]
        session["user_name"] = f"{usuario['nombres']} {usuario['apellidos']}"
        session["user_email"] = usuario["correo"]
        session["user_doc"] = usuario["numero_documento"]

        return jsonify({
            "status": "success",
            "message": "Inicio de sesión exitoso.",
            "usuario": {
                "id": usuario["id"],
                "nombres": usuario["nombres"],
                "apellidos": usuario["apellidos"],
                "correo": usuario["correo"],
                "tipo_documento": usuario["tipo_documento"],
                "numero_documento": usuario["numero_documento"],
                "bono_descuento": usuario["bono_descuento"],
                "codigo_bono": usuario["codigo_bono"]
            }
        }), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Error interno en la autenticación: {str(e)}"
        }), 500
    finally:
        if conn:
            conn.close()

# ==========================================================
# RUTAS ADICIONALES DE SESIÓN
# ==========================================================
@app.route("/current_user", methods=["GET"])
def current_user():
    """Ruta para consultar datos de la sesión activa."""
    if "user_id" in session:
        return jsonify({
            "status": "authenticated",
            "session": {
                "user_id": session["user_id"],
                "user_name": session["user_name"],
                "user_email": session["user_email"],
                "user_doc": session["user_doc"]
            }
        }), 200
    return jsonify({
        "status": "unauthenticated",
        "message": "No hay sesión activa."
    }), 401

@app.route("/logout", methods=["POST", "GET"])
def logout():
    """Cierra la sesión del usuario y redirige al login."""
    session.clear()
    if request.is_json:
        return jsonify({
            "status": "success",
            "message": "Sesión cerrada correctamente."
        }), 200
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)
