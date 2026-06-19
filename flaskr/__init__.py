import os
from datetime import datetime, timedelta
from flask import Flask
from flask import render_template
from .db import get_db
from flask import Flask, jsonify, request,redirect,url_for,session
from werkzeug.security import generate_password_hash, check_password_hash

HORARIO_INICIO = datetime.strptime("09:00", "%H:%M").time()
HORARIO_FIN = datetime.strptime("17:00", "%H:%M").time()
INTERVALO = timedelta(minutes=30)

def create_app(test_config=None):
    # create and configure the app
    app = Flask(__name__, instance_relative_config=True)
    
    app.config.from_mapping(
        SECRET_KEY='dev',
        DATABASE=os.path.join(os.path.dirname(__file__), 'flaskr.sqlite'),
    )

    if test_config is None:
        # load the instance config, if it exists, when not testing
        app.config.from_pyfile('config.py', silent=True)
    else:
        # load the test config if passed in
        app.config.from_mapping(test_config)

    # ensure the instance folder exists
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    
    @app.route('/')
    def index():
        return render_template('index.html')
    @app.route('/register')
    def registro():
        return render_template('auth/registro.html')
    @app.route('/login')
    def login():
        return render_template('auth/login.html')
    
    @app.route('/appointment')
    @app.route('/appointments', methods=['GET'])
    def appointment():
        db = get_db()

        # Parámetros de filtro
        fecha_inicio = request.args.get('fecha_inicio')
        fecha_fin = request.args.get('fecha_fin')

        query = """SELECT citas.id, citas.fecha, citas.hora, motivos.nombre, citas.estado
                   FROM citas 
                   INNER JOIN motivos ON motivos.id = citas.motivo_id"""
        params = []

        if fecha_inicio and fecha_fin:
            query += " WHERE citas.fecha BETWEEN ? AND ?"
            params.extend([fecha_inicio, fecha_fin])
        elif fecha_inicio:
            query += " WHERE citas.fecha >= ?"
            params.append(fecha_inicio)
        elif fecha_fin:
            query += " WHERE citas.fecha <= ?"
            params.append(fecha_fin)

        citas = db.execute(query, params).fetchall()

        # Obtener el usuario actual desde la sesión
        user_id = session.get('user_id')
        usuario = db.execute("SELECT roll FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        rol = usuario['roll'] if usuario else 'user'

        return render_template('appointment.html', citas=citas, rol=rol)

    @app.route('/approve/<int:cita_id>', methods=['POST'])
    def approve(cita_id):
        db = get_db()
        db.execute("UPDATE citas SET estado = 'aprobado' WHERE id = ?", (cita_id,))
        db.commit()
        return redirect(url_for('appointment'))
    @app.route('/appointmentUser')
    def appointmentUser():
        return render_template("appointmentUser.html")
    @app.route('/api/citas', methods=['GET', 'POST'])
    def api_citas():
        db = get_db()
        if request.method == 'GET':
            citas = db.execute("SELECT fecha, hora FROM citas").fetchall()
            fechas = {}

            for c in citas:
                fecha_str = str(c["fecha"])
                hora_str = str(c["hora"])
                fechas.setdefault(fecha_str, []).append(hora_str)

            slots_fijos = [
                "09:00","09:30","10:00","10:30",
                "11:00","11:30","12:00","12:30",
                "13:00","13:30","14:00","14:30",
                "15:00","15:30","16:00","16:30"
            ]

            eventos = []
            for fecha, horas in fechas.items():
                if set(horas) >= set(slots_fijos):
                    eventos.append({
                        "title": "Día ocupado",
                        "start": fecha,
                        "allDay": True,
                        "color": "red"
                    })

            return jsonify(eventos)

        elif request.method == 'POST':
            data = request.get_json()
            fecha = data.get("fecha")
            hora = data.get("hora")
            motivo_id = data.get("motivo")

            if not fecha or not hora or not motivo_id:
                return jsonify({"error": "Faltan datos"}), 400

            if "usuario_id" not in session:
                return jsonify({"error": "Debes iniciar sesión"}), 403

            cursor = db.cursor()
            cursor.execute("SELECT * FROM citas WHERE fecha = ? AND hora = ?", (fecha, hora))
            if cursor.fetchone():
                return jsonify({"error": "Horario ocupado"}), 400

            cursor.execute("""
                INSERT INTO citas (cliente_nombre, cliente_correo,fecha, hora, motivo_id)
                VALUES (?, ?, ?, ?,?)
            """, (session["usuario_id"],session["usuario_correo"], fecha, hora, motivo_id))
            db.commit()

            return jsonify({"mensaje": "Cita registrada con éxito"})


    @app.route('/api/horas_ocupadas/<fecha>')
    def api_horas_ocupadas(fecha):
        db = get_db()
        citas = db.execute("SELECT hora FROM citas WHERE fecha = ?", (fecha,)).fetchall()
        horas = [str(c["hora"]) for c in citas]
        return jsonify(horas)
    

    @app.route('/registroF', methods=['POST'])
    def registroF():
        nombre = request.form.get("nombre")
        email = request.form.get("email")
        password = request.form.get("password")

        db = get_db()
        cursor = db.cursor()

        # Verificar si el correo ya existe
        cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
        if cursor.fetchone():
            return jsonify({"mensaje": "El correo ya está registrado"}), 400

        # Insertar nuevo usuario
        password_hash = generate_password_hash(password)
        cursor.execute("""
            INSERT INTO usuarios (nombre, email, password)
            VALUES (?, ?, ?)
        """, (nombre, email, password_hash))
        session["usuario_id"] = cursor.lastrowid
        session["usuario_nombre"] = nombre
        session["usuario_correo"] = email
        db.commit()
        return  redirect(url_for('index'))
    
    @app.route('/loginF', methods=['POST'])
    def loginF():
        email = request.form.get("email")
        password = request.form.get("password")

        db = get_db()
        cursor = db.cursor()

        # Buscar usuario por email
        cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
        usuario = cursor.fetchone()

        if usuario is None:
            return "Usuario no encontrado", 400

        # Validar contraseña cifrada
        if check_password_hash(usuario["password"], password):
            session["usuario_id"] = usuario["id"]
            session["usuario_nombre"] = usuario["nombre"]
            session["usuario_correo"] = usuario["email"]
            session["usuario_roll"] = usuario["roll"]   # Guardamos el rol

            return redirect(url_for('index'))
        else:
            return "Contraseña incorrecta", 400

    @app.route('/logout')
    def logout():
        session.clear()
        return redirect(url_for('index'))
    @app.route('/api/motivos')
    def api_motivos():
        db = get_db()
        motivos = db.execute("SELECT id, nombre FROM motivos").fetchall()
        return jsonify([{"id": m["id"], "nombre": m["nombre"]} for m in motivos])
    from . import db
    db.init_app(app)
    return app
