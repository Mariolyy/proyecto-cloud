# 🎓 Repositorio UMSA — Sistema de Gestión de Tesis y Proyectos de Grado

Sistema web para la gestión de tesis y proyectos de grado de la Carrera de Informática de la UMSA.
Desarrollado con Flask + PostgreSQL + Nginx, desplegado con Docker Compose.

---

## ⚡ Levantar el proyecto (3 pasos)

### 1. Instalar Docker (solo la primera vez)
```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo usermod -aG docker $USER
# Cerrar sesión y volver a entrar para aplicar permisos
```

### 2. Clonar / descomprimir el proyecto y entrar a la carpeta
```bash
cd repositorio-umsa
```

### 3. Levantar todo
```bash
docker compose up --build
```

Espera ~1 minuto mientras construye las imágenes. Cuando veas:
```
umsa_flask  | [INFO] Booting worker with pid...
```
¡Ya está listo!

---

## 🌐 Acceder al sistema

Abre tu navegador en:
```
http://localhost
```

### Credenciales de prueba

| Rol       | Correo             | Contraseña |
|-----------|--------------------|------------|
| Admin     | admin@umsa.bo      | admin123   |
| Normal    | usuario@umsa.bo    | admin123   |

---

## 🔧 Comandos útiles

```bash
# Levantar en segundo plano
docker compose up -d --build

# Ver logs en tiempo real
docker compose logs -f

# Parar todo
docker compose down

# Parar y eliminar datos (base de datos incluida)
docker compose down -v

# Reiniciar solo Flask sin reconstruir
docker compose restart web
```

---

## 📁 Estructura del proyecto

```
repositorio-umsa/
├── docker-compose.yml      ← Orquestador de servicios
├── backend/
│   ├── app.py              ← Aplicación Flask principal
│   ├── requirements.txt    ← Dependencias Python
│   ├── Dockerfile
│   └── templates/          ← Páginas HTML
│       ├── base.html
│       ├── login.html
│       ├── index.html      ← Búsqueda y listado
│       ├── detalle.html    ← Ficha de documento
│       ├── subir.html      ← Subir documento (admin)
│       ├── admin.html      ← Panel de administración
│       └── error.html
├── nginx/
│   └── nginx.conf          ← Configuración del servidor web
└── db/
    └── init.sql            ← Esquema y datos iniciales
```

---

## 🔐 Funcionalidades

### Usuario normal
- Ver y buscar documentos por título, autor, año o área temática
- Ver ficha completa de cada tesis
- Descargar documentos PDF

### Administrador (además de lo anterior)
- Subir nuevos documentos PDF con sus metadatos
- Eliminar documentos del repositorio
- Panel de administración con estadísticas
- Gestión de usuarios (activar/desactivar)
- Registro de auditoría de todas las acciones

---

## 🛡️ Seguridad implementada
- Contraseñas encriptadas con bcrypt
- Control de acceso por roles (admin/normal)
- Registro de auditoría de todas las operaciones
- Validación de tipo de archivo en uploads (solo PDF)
- Protección contra rutas no autorizadas (403)

---

## 🏗️ Tecnologías

| Componente    | Tecnología             |
|---------------|------------------------|
| Backend       | Python 3.11 + Flask 3  |
| Base de datos | PostgreSQL 15          |
| Servidor web  | Nginx (proxy inverso)  |
| WSGI          | Gunicorn               |
| Contenedores  | Docker + Compose       |
| Frontend      | Bootstrap 5 + Jinja2   |
