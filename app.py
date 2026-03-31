from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from functools import wraps

app = Flask(__name__)
app.secret_key = "tienda_online_secret_2026"

DB_CONFIG = {
    "host": "localhost",
    "user": "tienda_user",
    "password": "1234",
    "database": "tienda_online",
    "port": 3306
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "id_usuario" not in session:
            flash("Debe iniciar sesión primero.", "warning")
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


def fetch_all(query, params=None):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def fetch_one(query, params=None):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        return cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def execute_query(query, params=None):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        conn.commit()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/")
def home():
    if "id_usuario" in session:
        return redirect(url_for("productos_mysql"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "id_usuario" in session:
        return redirect(url_for("productos_mysql"))

    if request.method == "POST":
        correo = request.form.get("correo")
        password = request.form.get("password")

        try:
            usuario = fetch_one(
                "SELECT * FROM usuarios WHERE mail = %s AND password = %s",
                (correo, password)
            )

            if usuario:
                session["id_usuario"] = usuario["id_usuario"]
                session["nombre"] = usuario["nombre"]
                session["mail"] = usuario["mail"]
                flash("Inicio de sesión correcto.", "success")
                return redirect(url_for("productos_mysql"))
            else:
                flash("Correo o contraseña incorrectos.", "danger")

        except mysql.connector.Error as e:
            flash(f"Error al iniciar sesión: {e}", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))


# =========================
# PRODUCTOS
# =========================
@app.route("/productos_mysql")
@login_required
def productos_mysql():
    try:
        productos = fetch_all("SELECT * FROM productos ORDER BY id_producto ASC")
        return render_template("productos_mysql.html", productos=productos)
    except mysql.connector.Error as e:
        flash(f"Error al cargar productos: {e}", "danger")
        return render_template("productos_mysql.html", productos=[])


@app.route("/agregar_producto_mysql", methods=["GET", "POST"])
@login_required
def agregar_producto_mysql():
    if request.method == "POST":
        nombre = request.form.get("nombre")
        descripcion = request.form.get("descripcion")
        precio = request.form.get("precio")
        stock = request.form.get("stock")

        try:
            execute_query(
                """
                INSERT INTO productos (nombre, descripcion, precio, stock)
                VALUES (%s, %s, %s, %s)
                """,
                (nombre, descripcion, precio, stock)
            )
            flash("Producto agregado correctamente.", "success")
            return redirect(url_for("productos_mysql"))
        except mysql.connector.Error as e:
            flash(f"Error al agregar producto: {e}", "danger")

    return render_template("agregar_producto_mysql.html")


@app.route("/editar_producto_mysql/<int:id>", methods=["GET", "POST"])
@login_required
def editar_producto_mysql(id):
    if request.method == "POST":
        nombre = request.form.get("nombre")
        descripcion = request.form.get("descripcion")
        precio = request.form.get("precio")
        stock = request.form.get("stock")

        try:
            execute_query(
                """
                UPDATE productos
                SET nombre = %s, descripcion = %s, precio = %s, stock = %s
                WHERE id_producto = %s
                """,
                (nombre, descripcion, precio, stock, id)
            )
            flash("Producto actualizado correctamente.", "success")
            return redirect(url_for("productos_mysql"))
        except mysql.connector.Error as e:
            flash(f"Error al actualizar producto: {e}", "danger")

    producto = fetch_one("SELECT * FROM productos WHERE id_producto = %s", (id,))
    if not producto:
        flash("Producto no encontrado.", "warning")
        return redirect(url_for("productos_mysql"))

    return render_template("editar_producto_mysql.html", producto=producto)


@app.route("/eliminar_producto_mysql/<int:id>")
@login_required
def eliminar_producto_mysql(id):
    try:
        execute_query("DELETE FROM productos WHERE id_producto = %s", (id,))
        flash("Producto eliminado correctamente.", "success")
    except mysql.connector.Error as e:
        flash(f"No se pudo eliminar el producto: {e}", "danger")

    return redirect(url_for("productos_mysql"))


# =========================
# CLIENTES
# =========================
@app.route("/clientes_mysql")
@login_required
def clientes_mysql():
    try:
        clientes = fetch_all("SELECT * FROM clientes ORDER BY id_cliente ASC")
        return render_template("clientes_mysql.html", clientes=clientes)
    except mysql.connector.Error as e:
        flash(f"Error al cargar clientes: {e}", "danger")
        return render_template("clientes_mysql.html", clientes=[])


@app.route("/agregar_cliente_mysql", methods=["GET", "POST"])
@login_required
def agregar_cliente_mysql():
    if request.method == "POST":
        nombre = request.form.get("nombre")
        apellido = request.form.get("apellido")
        correo = request.form.get("correo")
        telefono = request.form.get("telefono")
        direccion = request.form.get("direccion")

        try:
            execute_query(
                """
                INSERT INTO clientes (nombre, apellido, correo, telefono, direccion)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (nombre, apellido, correo, telefono, direccion)
            )
            flash("Cliente agregado correctamente.", "success")
            return redirect(url_for("clientes_mysql"))
        except mysql.connector.Error as e:
            flash(f"Error al agregar cliente: {e}", "danger")

    return render_template("agregar_cliente_mysql.html")


@app.route("/editar_cliente_mysql/<int:id>", methods=["GET", "POST"])
@login_required
def editar_cliente_mysql(id):
    if request.method == "POST":
        nombre = request.form.get("nombre")
        apellido = request.form.get("apellido")
        correo = request.form.get("correo")
        telefono = request.form.get("telefono")
        direccion = request.form.get("direccion")

        try:
            execute_query(
                """
                UPDATE clientes
                SET nombre = %s, apellido = %s, correo = %s, telefono = %s, direccion = %s
                WHERE id_cliente = %s
                """,
                (nombre, apellido, correo, telefono, direccion, id)
            )
            flash("Cliente actualizado correctamente.", "success")
            return redirect(url_for("clientes_mysql"))
        except mysql.connector.Error as e:
            flash(f"Error al actualizar cliente: {e}", "danger")

    cliente = fetch_one("SELECT * FROM clientes WHERE id_cliente = %s", (id,))
    if not cliente:
        flash("Cliente no encontrado.", "warning")
        return redirect(url_for("clientes_mysql"))

    return render_template("editar_cliente_mysql.html", cliente=cliente)


@app.route("/eliminar_cliente_mysql/<int:id>")
@login_required
def eliminar_cliente_mysql(id):
    try:
        execute_query("DELETE FROM clientes WHERE id_cliente = %s", (id,))
        flash("Cliente eliminado correctamente.", "success")
    except mysql.connector.Error as e:
        flash(f"No se pudo eliminar el cliente: {e}", "danger")

    return redirect(url_for("clientes_mysql"))


# =========================
# USUARIOS
# =========================
@app.route("/usuarios_mysql")
@login_required
def usuarios_mysql():
    try:
        usuarios = fetch_all("SELECT * FROM usuarios ORDER BY id_usuario ASC")
        return render_template("usuarios_mysql.html", usuarios=usuarios)
    except mysql.connector.Error as e:
        flash(f"Error al cargar usuarios: {e}", "danger")
        return render_template("usuarios_mysql.html", usuarios=[])


@app.route("/agregar_usuario_mysql", methods=["GET", "POST"])
@login_required
def agregar_usuario_mysql():
    if request.method == "POST":
        nombre = request.form.get("nombre")
        mail = request.form.get("mail")
        password = request.form.get("password")

        try:
            execute_query(
                """
                INSERT INTO usuarios (nombre, mail, password)
                VALUES (%s, %s, %s)
                """,
                (nombre, mail, password)
            )
            flash("Usuario agregado correctamente.", "success")
            return redirect(url_for("usuarios_mysql"))
        except mysql.connector.Error as e:
            flash(f"Error al agregar usuario: {e}", "danger")

    return render_template("agregar_usuario_mysql.html")


@app.route("/editar_usuario_mysql/<int:id>", methods=["GET", "POST"])
@login_required
def editar_usuario_mysql(id):
    if request.method == "POST":
        nombre = request.form.get("nombre")
        mail = request.form.get("mail")
        password = request.form.get("password")

        try:
            execute_query(
                """
                UPDATE usuarios
                SET nombre = %s, mail = %s, password = %s
                WHERE id_usuario = %s
                """,
                (nombre, mail, password, id)
            )
            flash("Usuario actualizado correctamente.", "success")
            return redirect(url_for("usuarios_mysql"))
        except mysql.connector.Error as e:
            flash(f"Error al actualizar usuario: {e}", "danger")

    usuario = fetch_one("SELECT * FROM usuarios WHERE id_usuario = %s", (id,))
    if not usuario:
        flash("Usuario no encontrado.", "warning")
        return redirect(url_for("usuarios_mysql"))

    return render_template("editar_usuario_mysql.html", usuario=usuario)


@app.route("/eliminar_usuario_mysql/<int:id>")
@login_required
def eliminar_usuario_mysql(id):
    try:
        execute_query("DELETE FROM usuarios WHERE id_usuario = %s", (id,))
        flash("Usuario eliminado correctamente.", "success")
    except mysql.connector.Error as e:
        flash(f"No se pudo eliminar el usuario: {e}", "danger")

    return redirect(url_for("usuarios_mysql"))


# =========================
# RELACIONES
# =========================
@app.route("/relaciones")
@login_required
def relaciones():
    try:
        datos = fetch_all(
            """
            SELECT
                f.id_factura,
                DATE_FORMAT(f.fecha, '%Y-%m-%d %H:%i:%s') AS fecha,
                CONCAT(c.nombre, ' ', c.apellido) AS cliente,
                u.nombre AS usuario,
                p.nombre AS producto,
                d.cantidad,
                d.precio_unitario,
                d.subtotal,
                f.total
            FROM facturas f
            INNER JOIN clientes c ON f.id_cliente = c.id_cliente
            INNER JOIN usuarios u ON f.id_usuario = u.id_usuario
            INNER JOIN detalle_factura d ON f.id_factura = d.id_factura
            INNER JOIN productos p ON d.id_producto = p.id_producto
            ORDER BY f.id_factura ASC, d.id_detalle ASC
            """
        )
        return render_template("relaciones.html", datos=datos)
    except mysql.connector.Error as e:
        flash(f"Error al cargar relaciones: {e}", "danger")
        return render_template("relaciones.html", datos=[])


if __name__ == "__main__":
    app.run(debug=True)