import os
import bcrypt
from datetime import datetime
from flask import (Flask, render_template, request, redirect, url_for,
                   flash, send_from_directory, abort, jsonify)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user,
                         logout_user, login_required, current_user)
from werkzeug.utils import secure_filename

# ── Configuración ─────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY']       = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'postgresql://umsa_user:umsa_pass_2025@db:5432/repositorio_umsa')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER']    = os.environ.get('UPLOAD_FOLDER', '/app/uploads')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024   # 50 MB máximo
ALLOWED_EXTENSIONS = {'pdf'}

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Debes iniciar sesión para acceder.'
login_manager.login_message_category = 'warning'

# ── Modelos ───────────────────────────────────────────────────────
class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'
    id          = db.Column(db.Integer, primary_key=True)
    nombre      = db.Column(db.String(120), nullable=False)
    email       = db.Column(db.String(120), unique=True, nullable=False)
    password    = db.Column(db.String(256), nullable=False)
    rol         = db.Column(db.String(20), default='normal')
    activo      = db.Column(db.Boolean, default=True)
    creado_en   = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def es_admin(self):
        return self.rol == 'admin'

    def get_id(self):
        return str(self.id)

    def is_active(self):
        return self.activo


class Documento(db.Model):
    __tablename__ = 'documentos'
    id              = db.Column(db.Integer, primary_key=True)
    titulo          = db.Column(db.String(300), nullable=False)
    autor           = db.Column(db.String(200), nullable=False)
    tutor           = db.Column(db.String(200))
    anio            = db.Column(db.Integer, nullable=False)
    area_tematica   = db.Column(db.String(100))
    palabras_clave  = db.Column(db.String(500))
    resumen         = db.Column(db.Text)
    nombre_archivo  = db.Column(db.String(300), nullable=False)
    tamano_bytes    = db.Column(db.BigInteger, default=0)
    descargas       = db.Column(db.Integer, default=0)
    subido_por      = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    subido_en       = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def tamano_legible(self):
        b = self.tamano_bytes or 0
        for u in ['B', 'KB', 'MB', 'GB']:
            if b < 1024:
                return f"{b:.1f} {u}"
            b /= 1024
        return f"{b:.1f} TB"


class Auditoria(db.Model):
    __tablename__ = 'auditoria'
    id          = db.Column(db.Integer, primary_key=True)
    usuario_id  = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    accion      = db.Column(db.String(100), nullable=False)
    detalle     = db.Column(db.Text)
    ip          = db.Column(db.String(60))
    fecha       = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))


# ── Helpers ───────────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def registrar_auditoria(accion, detalle=''):
    try:
        log = Auditoria(
            usuario_id=current_user.id if current_user.is_authenticated else None,
            accion=accion,
            detalle=detalle,
            ip=request.remote_addr
        )
        db.session.add(log)
        db.session.commit()
    except Exception:
        db.session.rollback()


# ── Rutas: Autenticación ──────────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').encode('utf-8')

        usuario = Usuario.query.filter_by(email=email, activo=True).first()
        if usuario and bcrypt.checkpw(password, usuario.password.encode('utf-8')):
            login_user(usuario, remember=False)
            registrar_auditoria('LOGIN', f'Inicio de sesión exitoso: {email}')
            flash(f'Bienvenido/a, {usuario.nombre.split()[0]}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            registrar_auditoria('LOGIN_FALLIDO', f'Intento fallido: {email}')
            flash('Correo o contraseña incorrectos.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    registrar_auditoria('LOGOUT', f'Cierre de sesión: {current_user.email}')
    logout_user()
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('login'))


# ── Rutas: Repositorio ────────────────────────────────────────────
@app.route('/')
@login_required
def index():
    q      = request.args.get('q', '').strip()
    area   = request.args.get('area', '').strip()
    anio   = request.args.get('anio', '').strip()
    pagina = request.args.get('pagina', 1, type=int)

    query = Documento.query

    if q:
        termino = f'%{q}%'
        query = query.filter(
            db.or_(
                Documento.titulo.ilike(termino),
                Documento.autor.ilike(termino),
                Documento.palabras_clave.ilike(termino),
                Documento.resumen.ilike(termino)
            )
        )
    if area:
        query = query.filter(Documento.area_tematica.ilike(f'%{area}%'))
    if anio:
        try:
            query = query.filter(Documento.anio == int(anio))
        except ValueError:
            pass

    query = query.order_by(Documento.subido_en.desc())
    paginacion = query.paginate(page=pagina, per_page=10, error_out=False)

    areas = db.session.query(Documento.area_tematica).distinct().filter(
        Documento.area_tematica != None).all()
    anios = db.session.query(Documento.anio).distinct().order_by(
        Documento.anio.desc()).all()

    return render_template('index.html',
        docs=paginacion.items,
        paginacion=paginacion,
        q=q, area=area, anio=anio,
        areas=[a[0] for a in areas],
        anios=[a[0] for a in anios],
        total=paginacion.total
    )


@app.route('/documento/<int:doc_id>')
@login_required
def ver_documento(doc_id):
    doc = Documento.query.get_or_404(doc_id)
    return render_template('detalle.html', doc=doc)


@app.route('/descargar/<int:doc_id>')
@login_required
def descargar(doc_id):
    doc = Documento.query.get_or_404(doc_id)
    ruta = app.config['UPLOAD_FOLDER']
    archivo = doc.nombre_archivo

    # Si es demo, envía el PDF placeholder
    if not os.path.exists(os.path.join(ruta, archivo)):
        abort(404)

    doc.descargas += 1
    db.session.commit()
    registrar_auditoria('DESCARGA', f'Documento ID {doc_id}: {doc.titulo}')
    return send_from_directory(ruta, archivo, as_attachment=True,
                               download_name=archivo)


# ── Rutas: Administración ─────────────────────────────────────────
@app.route('/subir', methods=['GET', 'POST'])
@login_required
def subir():
    if not current_user.es_admin:
        abort(403)

    if request.method == 'POST':
        titulo   = request.form.get('titulo', '').strip()
        autor    = request.form.get('autor', '').strip()
        tutor    = request.form.get('tutor', '').strip()
        anio     = request.form.get('anio', '').strip()
        area     = request.form.get('area', '').strip()
        keywords = request.form.get('palabras_clave', '').strip()
        resumen  = request.form.get('resumen', '').strip()
        archivo  = request.files.get('archivo')

        errores = []
        if not titulo:   errores.append('El título es obligatorio.')
        if not autor:    errores.append('El autor es obligatorio.')
        if not anio or not anio.isdigit():
            errores.append('El año debe ser un número válido.')
        if not archivo or archivo.filename == '':
            errores.append('Debes seleccionar un archivo PDF.')
        elif not allowed_file(archivo.filename):
            errores.append('Solo se permiten archivos PDF.')

        if errores:
            for e in errores:
                flash(e, 'danger')
            return render_template('subir.html')

        nombre_seguro = secure_filename(archivo.filename)
        # Evitar colisiones: prefijo con timestamp
        ts = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
        nombre_final = ts + nombre_seguro
        ruta_final   = os.path.join(app.config['UPLOAD_FOLDER'], nombre_final)
        archivo.save(ruta_final)
        tamano = os.path.getsize(ruta_final)

        doc = Documento(
            titulo=titulo, autor=autor, tutor=tutor or None,
            anio=int(anio), area_tematica=area or None,
            palabras_clave=keywords or None, resumen=resumen or None,
            nombre_archivo=nombre_final, tamano_bytes=tamano,
            subido_por=current_user.id
        )
        db.session.add(doc)
        db.session.commit()
        registrar_auditoria('SUBIDA', f'Nuevo documento: {titulo} ({nombre_final})')
        flash(f'Documento "{titulo}" subido correctamente.', 'success')
        return redirect(url_for('index'))

    return render_template('subir.html')


@app.route('/eliminar/<int:doc_id>', methods=['POST'])
@login_required
def eliminar(doc_id):
    if not current_user.es_admin:
        abort(403)

    doc = Documento.query.get_or_404(doc_id)
    titulo = doc.titulo
    archivo = os.path.join(app.config['UPLOAD_FOLDER'], doc.nombre_archivo)

    try:
        if os.path.exists(archivo):
            os.remove(archivo)
    except OSError:
        pass

    db.session.delete(doc)
    db.session.commit()
    registrar_auditoria('ELIMINACION', f'Documento eliminado: {titulo}')
    flash(f'Documento "{titulo}" eliminado correctamente.', 'success')
    return redirect(url_for('index'))


@app.route('/admin')
@login_required
def admin():
    if not current_user.es_admin:
        abort(403)

    total_docs      = Documento.query.count()
    total_usuarios  = Usuario.query.count()
    total_descargas = db.session.query(db.func.sum(Documento.descargas)).scalar() or 0
    total_bytes     = db.session.query(db.func.sum(Documento.tamano_bytes)).scalar() or 0

    # Convertir bytes a MB
    total_mb = total_bytes / (1024 * 1024)

    logs  = Auditoria.query.order_by(Auditoria.fecha.desc()).limit(20).all()
    users = Usuario.query.order_by(Usuario.creado_en.desc()).all()
    docs_recientes = Documento.query.order_by(Documento.subido_en.desc()).limit(5).all()

    return render_template('admin.html',
        total_docs=total_docs,
        total_usuarios=total_usuarios,
        total_descargas=total_descargas,
        total_mb=round(total_mb, 2),
        logs=logs,
        users=users,
        docs_recientes=docs_recientes
    )


@app.route('/admin/usuario/toggle/<int:user_id>', methods=['POST'])
@login_required
def toggle_usuario(user_id):
    if not current_user.es_admin:
        abort(403)
    if user_id == current_user.id:
        flash('No puedes desactivar tu propia cuenta.', 'warning')
        return redirect(url_for('admin'))

    u = Usuario.query.get_or_404(user_id)
    u.activo = not u.activo
    db.session.commit()
    estado = 'activado' if u.activo else 'desactivado'
    registrar_auditoria('USUARIO_TOGGLE', f'Usuario {u.email} {estado}')
    flash(f'Usuario {u.email} {estado}.', 'success')
    return redirect(url_for('admin'))


# ── Error handlers ────────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template('error.html', codigo=403,
        mensaje='No tienes permiso para acceder a esta sección.'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', codigo=404,
        mensaje='La página o recurso solicitado no existe.'), 404


# ── Init ──────────────────────────────────────────────────────────
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=False)
