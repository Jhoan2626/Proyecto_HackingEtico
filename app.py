import sqlite3
import os
import random
import string
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, session, render_template, redirect, url_for, flash
from database import init_db, get_db_connection

app = Flask(__name__)
# 1. Configuración de Secret Key para sesiones y mensajes Flash
app.secret_key = os.environ.get("SECRET_KEY", "super_secret_key_ndrgld_2026")

# Inicialización automática de la base de datos Data_NDRGLD.db
init_db()

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

# ==========================================================
# 1. RUTA DE REGISTRO (/register) CON FLASH MESSAGES
# ==========================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return render_template("register.html")

    data = request.get_json() if request.is_json else request.form.to_dict()

    # Recibir campos
    nombres = data.get("nombres", "").strip()
    apellidos = data.get("apellidos", "").strip()
    tipo_documento = data.get("tipo_documento", "").strip()
    numero_documento = data.get("numero_documento", "").strip()
    fecha_nacimiento = data.get("fecha_nacimiento", "").strip()
    correo = data.get("correo", "").strip().lower()
    password = data.get("password", "")
    validacion_password = data.get("validacion_password", "")

    # Validación de campos obligatorios
    if not all([nombres, apellidos, tipo_documento, numero_documento, fecha_nacimiento, correo, password, validacion_password]):
        flash("Todos los campos son obligatorios", "error")
        print("[WARN] Intento de registro con campos incompletos.")
        if request.is_json:
            return jsonify({"status": "error", "message": "Todos los campos son obligatorios"}), 400
        return redirect(url_for("register"))

    # Validación de tipos de documento válidos
    tipos_permitidos = ['Cédula de ciudadanía', 'Tarjeta de identidad', 'Cédula de extranjería']
    if tipo_documento not in tipos_permitidos:
        flash("Tipo de documento inválido", "error")
        if request.is_json:
            return jsonify({"status": "error", "message": "Tipo de documento inválido"}), 400
        return redirect(url_for("register"))

    # Validar si las contraseñas coinciden
    if password != validacion_password:
        flash("Las contraseñas no coinciden", "error")
        print(f"[WARN] Registro fallido: Las contraseñas no coinciden ({correo})")
        if request.is_json:
            return jsonify({"status": "error", "message": "Las contraseñas no coinciden"}), 400
        return redirect(url_for("register"))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Validar si el correo o el número de documento ya existen
        cursor.execute(
            "SELECT correo, numero_documento FROM usuarios WHERE correo = ? OR numero_documento = ?",
            (correo, numero_documento)
        )
        existente = cursor.fetchone()

        if existente:
            flash("El correo o documento ya se encuentra registrado", "error")
            print(f"[WARN] Registro duplicado: Correo '{correo}' o documento '{numero_documento}' ya existen.")
            if request.is_json:
                return jsonify({"status": "error", "message": "El correo o documento ya se encuentra registrado"}), 409
            return redirect(url_for("register"))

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
        print(f"[SUCCESS] Usuario guardado en Data_NDRGLD.db | ID: {nuevo_id} | Correo: {correo} | Nombres: {nombres} {apellidos}")

        flash("Registro exitoso. Inicia sesión a continuación.", "success")
        if request.is_json:
            return jsonify({
                "status": "success",
                "message": "Registro exitoso.",
                "redirect": url_for("login")
            }), 201
        return redirect(url_for("login"))

    except sqlite3.IntegrityError as e:
        if conn:
            conn.rollback()
        flash("El correo o documento ya se encuentra registrado", "error")
        print(f"[ERROR SQLITE INTEGRITY] {str(e)}")
        if request.is_json:
            return jsonify({"status": "error", "message": "El correo o documento ya se encuentra registrado"}), 409
        return redirect(url_for("register"))
    except Exception as e:
        if conn:
            conn.rollback()
        flash(f"Error interno del servidor: {str(e)}", "error")
        print(f"[ERROR GENERAL EN REGISTRO] {str(e)}")
        if request.is_json:
            return jsonify({"status": "error", "message": str(e)}), 500
        return redirect(url_for("register"))
    finally:
        if conn:
            conn.close()

# ==========================================================
# 2. RUTA DE LOGIN (/login) CON FLASH MESSAGES
# ==========================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return render_template("login.html")

    data = request.get_json() if request.is_json else request.form.to_dict()

    correo = data.get("correo", "").strip().lower()
    password = data.get("password", "")

    # Validación de campos
    if not correo or not password:
        flash("El correo y la contraseña son requeridos", "error")
        print("[WARN] Intento de login con datos incompletos.")
        if request.is_json:
            return jsonify({"status": "error", "message": "El correo y la contraseña son requeridos"}), 400
        return redirect(url_for("login"))

    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Consulta directa en Data_NDRGLD.db por correo
        cursor.execute("SELECT * FROM usuarios WHERE correo = ?", (correo,))
        usuario = cursor.fetchone()

        # 1. Si la consulta no devuelve ningún usuario
        if not usuario:
            flash("Usuario no encontrado", "error")
            print(f"[WARN] Login fallido: Usuario no encontrado para el correo '{correo}'.")
            if request.is_json:
                return jsonify({"status": "error", "message": "Usuario no encontrado"}), 404
            return redirect(url_for("login"))

        # 2. Si la contraseña en texto plano no coincide
        if usuario["password"] != password:
            flash("Contraseña incorrecta", "error")
            print(f"[WARN] Login fallido: Contraseña incorrecta para el usuario '{correo}'.")
            if request.is_json:
                return jsonify({"status": "error", "message": "Contraseña incorrecta"}), 401
            return redirect(url_for("login"))

        # Inicio de sesión en Flask
        session.clear()
        session["user_id"] = usuario["id"]
        session["user_name"] = f"{usuario['nombres']} {usuario['apellidos']}"
        session["user_email"] = usuario["correo"]
        session["user_doc"] = usuario["numero_documento"]

        print(f"[SUCCESS] Sesión iniciada con éxito para: {usuario['correo']} (ID: {usuario['id']}). Redirigiendo a /dashboard")

        if request.is_json:
            return jsonify({
                "status": "success",
                "message": "Inicio de sesión exitoso.",
                "redirect": url_for("dashboard")
            }), 200
        return redirect(url_for("dashboard"))

    except Exception as e:
        flash(f"Error interno en la autenticación: {str(e)}", "error")
        print(f"[ERROR GENERAL EN LOGIN] {str(e)}")
        if request.is_json:
            return jsonify({"status": "error", "message": str(e)}), 500
        return redirect(url_for("login"))
    finally:
        if conn:
            conn.close()

# ==========================================================
# 3. RUTA DEL DASHBOARD (/dashboard - CON VIGENCIA DE CUPÓN)
# ==========================================================
@app.route("/dashboard")
def dashboard():
    # Protección de ruta
    if "user_id" not in session:
        print("[AUTH] Intento de acceso no autorizado a /dashboard. Redirigiendo a /login.")
        flash("Debes iniciar sesión para acceder al dashboard", "error")
        return redirect(url_for("login"))

    user_id = session["user_id"]
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # Consultar usuario actual
        cursor.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,))
        usuario = cursor.fetchone()

        if not usuario:
            session.clear()
            print(f"[AUTH] Usuario con ID {user_id} no encontrado en la base de datos.")
            return redirect(url_for("login"))

        descuento = usuario["bono_descuento"]
        codigo_bono = usuario["codigo_bono"]

        # Si no tiene cupón asignado, generar uno aleatorio (30, 40 o 50) y código alfanumérico
        if descuento is None or not codigo_bono:
            descuento = random.choice([30, 40, 50])
            codigo_aleatorio = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            codigo_bono = f"UNDERGOLD-{descuento}-{codigo_aleatorio}"

            # Actualizar en la base de datos Data_NDRGLD.db
            cursor.execute("""
                UPDATE usuarios
                SET bono_descuento = ?, codigo_bono = ?
                WHERE id = ?
            """, (descuento, codigo_bono, user_id))
            conn.commit()

            print(f"[COUPON GENERADO] Bono de {descuento}% OFF asignado a {usuario['correo']} | Código: {codigo_bono}")
        else:
            print(f"[COUPON EXISTENTE] Usuario {usuario['correo']} ya posee bono: {descuento}% OFF | Código: {codigo_bono}")

        # Cálculo de fechas de vigencia del cupón
        try:
            if usuario["fecha_registro"]:
                fecha_emision = datetime.strptime(str(usuario["fecha_registro"])[:19], "%Y-%m-%d %H:%M:%S")
            else:
                fecha_emision = datetime.now()
        except Exception:
            fecha_emision = datetime.now()

        # Inicio: 7 días después | Fin: 14 días después
        fecha_inicio = fecha_emision + timedelta(days=7)
        fecha_fin = fecha_emision + timedelta(days=14)

        fecha_inicio_vigencia = fecha_inicio.strftime("%d/%m/%Y")
        fecha_fin_vigencia = fecha_fin.strftime("%d/%m/%Y")

        print(f"[VIGENCIA] Cupón válido desde {fecha_inicio_vigencia} hasta {fecha_fin_vigencia}")

        return render_template(
            "dashboard.html",
            usuario=usuario,
            descuento=descuento,
            codigo_bono=codigo_bono,
            fecha_inicio_vigencia=fecha_inicio_vigencia,
            fecha_fin_vigencia=fecha_fin_vigencia
        )

    except Exception as e:
        print(f"[ERROR EN DASHBOARD] {str(e)}")
        return f"Error cargando el dashboard: {str(e)}", 500
    finally:
        if conn:
            conn.close()

# ==========================================================
# 4. RUTA DE LOGOUT (/logout)
# ==========================================================
@app.route("/logout", methods=["POST", "GET"])
def logout():
    correo = session.get("user_email", "desconocido")
    session.clear()
    print(f"[INFO] Sesión cerrada para el usuario: {correo}")
    flash("Sesión cerrada correctamente", "success")
    if request.is_json:
        return jsonify({
            "status": "success",
            "message": "Sesión cerrada correctamente.",
            "redirect": url_for("login")
        }), 200
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)