from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import json
import os

app = Flask(__name__)
app.secret_key = "wampar2026"

ADMIN_USUARIO = "admin"
ADMIN_PASSWORD = "wampar123"
ARCHIVO_USUARIOS = "data/usuarios.txt"
ARCHIVO_CONTACTOS = "data/contactos.json"

os.makedirs("data", exist_ok=True)


def buscar_usuario(correo):
    try:
        with open(ARCHIVO_USUARIOS, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                datos = linea.strip().split(",")
                if datos[0] == correo:
                    return datos
    except FileNotFoundError:
        pass
    return None


def guardar_usuario(nombre, correo, password):
    with open(ARCHIVO_USUARIOS, "a", encoding="utf-8") as archivo:
        archivo.write(f"{correo},{nombre},{password}\n")


# PAGINA PRINCIPAL (publica)
@app.route("/")
def index():
    nombre = session.get("nombre", None)
    return render_template("index.html", nombre=nombre)


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario" in session:
        if session["usuario"] == ADMIN_USUARIO:
            return redirect(url_for("admin"))
        return redirect(url_for("index"))

    mensaje = ""
    if request.method == "POST":
        correo = request.form["correo"]
        password = request.form["password"]

        if correo == ADMIN_USUARIO and password == ADMIN_PASSWORD:
            session["usuario"] = ADMIN_USUARIO
            session["nombre"] = "Admin"
            return redirect(url_for("admin"))

        datos = buscar_usuario(correo)
        if datos and datos[2] == password:
            session["usuario"] = correo
            session["nombre"] = datos[1]
            return redirect(url_for("index"))
        else:
            mensaje = "Correo o contraseña incorrectos."

    return render_template("login.html", mensaje=mensaje)


# REGISTRO
@app.route("/registro", methods=["GET", "POST"])
def registro():
    mensaje = ""
    tipo = ""
    if request.method == "POST":
        nombre = request.form["nombre"]
        correo = request.form["correo"]
        password = request.form["password"]

        if buscar_usuario(correo):
            mensaje = "Este correo ya está registrado."
            tipo = "error"
        else:
            guardar_usuario(nombre, correo, password)
            mensaje = "Cuenta creada. Ya puedes iniciar sesión."
            tipo = "ok"

    return render_template("registro.html", mensaje=mensaje, tipo=tipo)


# PANEL ADMIN
@app.route("/admin")
def admin():
    if session.get("usuario") != ADMIN_USUARIO:
        return redirect(url_for("login"))

    usuarios = []
    try:
        with open(ARCHIVO_USUARIOS, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                datos = linea.strip().split(",")
                if len(datos) >= 2:
                    usuarios.append({"correo": datos[0], "nombre": datos[1]})
    except FileNotFoundError:
        pass

    contactos = []
    if os.path.exists(ARCHIVO_CONTACTOS):
        with open(ARCHIVO_CONTACTOS, "r", encoding="utf-8") as f:
            try:
                contactos = json.load(f)
            except:
                pass

    return render_template("admin.html", usuarios=usuarios, contactos=contactos)


# CERRAR SESION
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# API CONTACTO
@app.route("/api/contacto", methods=["POST"])
def contacto():
    data = request.get_json()
    nombre = data.get("nombre", "")
    correo = data.get("correo", "")
    mensaje = data.get("mensaje", "")

    contactos = []
    if os.path.exists(ARCHIVO_CONTACTOS):
        with open(ARCHIVO_CONTACTOS, "r", encoding="utf-8") as f:
            try:
                contactos = json.load(f)
            except:
                pass

    contactos.append({"nombre": nombre, "correo": correo, "mensaje": mensaje})

    with open(ARCHIVO_CONTACTOS, "w", encoding="utf-8") as f:
        json.dump(contactos, f, ensure_ascii=False, indent=2)

    return jsonify({"success": True})


if __name__ == "__main__":
    app.run(debug=True)


# API ADMIN - GESTIÓN USUARIOS
@app.route("/api/admin/usuario", methods=["POST"])
def admin_usuario():
    if session.get("usuario") != ADMIN_USUARIO:
        return jsonify({"success": False, "mensaje": "No autorizado."})

    data = request.get_json()
    accion = data.get("accion")
    correo = data.get("correo", "").strip()
    nuevo_nombre = data.get("nombre", "").strip()
    nuevo_password = data.get("password", "").strip()

    # BUSCAR
    if accion == "buscar":
        datos = buscar_usuario(correo)
        if datos:
            return jsonify({"success": True, "mensaje": "Usuario encontrado.", "usuario": {"nombre": datos[1], "correo": datos[0]}})
        return jsonify({"success": False, "mensaje": "Correo no encontrado."})

    # MODIFICAR
    elif accion == "modificar":
        lineas = []
        encontrado = False
        try:
            with open(ARCHIVO_USUARIOS, "r", encoding="utf-8") as f:
                for linea in f:
                    datos = linea.strip().split(",")
                    if datos[0] == correo:
                        nombre_final = nuevo_nombre if nuevo_nombre else datos[1]
                        pass_final = nuevo_password if nuevo_password else datos[2]
                        lineas.append(f"{correo},{nombre_final},{pass_final}\n")
                        encontrado = True
                    else:
                        lineas.append(linea)
            with open(ARCHIVO_USUARIOS, "w", encoding="utf-8") as f:
                f.writelines(lineas)
            if encontrado:
                return jsonify({"success": True, "mensaje": "Usuario modificado correctamente."})
            return jsonify({"success": False, "mensaje": "Correo no encontrado."})
        except FileNotFoundError:
            return jsonify({"success": False, "mensaje": "No hay usuarios registrados."})

    # ELIMINAR
    elif accion == "eliminar":
        lineas = []
        encontrado = False
        try:
            with open(ARCHIVO_USUARIOS, "r", encoding="utf-8") as f:
                for linea in f:
                    datos = linea.strip().split(",")
                    if datos[0] == correo:
                        encontrado = True
                    else:
                        lineas.append(linea)
            with open(ARCHIVO_USUARIOS, "w", encoding="utf-8") as f:
                f.writelines(lineas)
            if encontrado:
                return jsonify({"success": True, "mensaje": "Usuario eliminado correctamente."})
            return jsonify({"success": False, "mensaje": "Correo no encontrado."})
        except FileNotFoundError:
            return jsonify({"success": False, "mensaje": "No hay usuarios registrados."})

    return jsonify({"success": False, "mensaje": "Acción no válida."})
