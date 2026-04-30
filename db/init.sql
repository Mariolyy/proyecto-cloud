-- ============================================================
--  REPOSITORIO UMSA — Script de inicialización de base de datos
-- ============================================================

-- Tabla de usuarios
CREATE TABLE IF NOT EXISTS usuarios (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(120) NOT NULL,
    email       VARCHAR(120) UNIQUE NOT NULL,
    password    VARCHAR(256) NOT NULL,
    rol         VARCHAR(20) NOT NULL DEFAULT 'normal',  -- 'admin' o 'normal'
    activo      BOOLEAN DEFAULT TRUE,
    creado_en   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de documentos (tesis / proyectos de grado)
CREATE TABLE IF NOT EXISTS documentos (
    id              SERIAL PRIMARY KEY,
    titulo          VARCHAR(300) NOT NULL,
    autor           VARCHAR(200) NOT NULL,
    tutor           VARCHAR(200),
    anio            INTEGER NOT NULL,
    area_tematica   VARCHAR(100),
    palabras_clave  VARCHAR(500),
    resumen         TEXT,
    nombre_archivo  VARCHAR(300) NOT NULL,
    tamano_bytes    BIGINT DEFAULT 0,
    descargas       INTEGER DEFAULT 0,
    subido_por      INTEGER REFERENCES usuarios(id),
    subido_en       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de auditoría (log de actividades)
CREATE TABLE IF NOT EXISTS auditoria (
    id          SERIAL PRIMARY KEY,
    usuario_id  INTEGER REFERENCES usuarios(id),
    accion      VARCHAR(100) NOT NULL,
    detalle     TEXT,
    ip          VARCHAR(60),
    fecha       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ── Datos iniciales ──────────────────────────────────────────────

-- Admin por defecto: admin@umsa.bo / admin123
-- (Hash bcrypt de "admin123")
INSERT INTO usuarios (nombre, email, password, rol) VALUES
(
    'Administrador UMSA',
    'admin@umsa.bo',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMqJqhCanp0WNzl3bpwcSmcqHi',
    'admin'
),
(
    'Usuario Demo',
    'usuario@umsa.bo',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMqJqhCanp0WNzl3bpwcSmcqHi',
    'normal'
)
ON CONFLICT (email) DO NOTHING;

-- Documentos de ejemplo
INSERT INTO documentos (titulo, autor, tutor, anio, area_tematica, palabras_clave, resumen, nombre_archivo, tamano_bytes, subido_por) VALUES
(
    'Sistema de Gestión de Inventarios con Código QR para PyMEs en Bolivia',
    'García Mamani, Carlos Andrés',
    'Dr. Quispe Flores, Roberto',
    2023,
    'Sistemas de Información',
    'inventario, QR, PyME, Bolivia, gestión',
    'El presente trabajo desarrolla un sistema de gestión de inventarios que integra tecnología de código QR para pequeñas y medianas empresas del sector comercial en Bolivia, reduciendo tiempos de registro en un 60%.',
    'demo_tesis_garcia_2023.pdf',
    2048000,
    1
),
(
    'Aplicación Móvil para el Monitoreo de Calidad del Aire en La Paz usando IoT',
    'Condori López, María Fernanda',
    'Mg. Quisbert Alvarado, Ana',
    2024,
    'Internet de las Cosas',
    'IoT, calidad del aire, La Paz, contaminación, mobile',
    'Desarrollo de una aplicación móvil multiplataforma que recibe datos en tiempo real de sensores IoT distribuidos en puntos estratégicos de la ciudad de La Paz para monitorear los niveles de contaminación atmosférica.',
    'demo_tesis_condori_2024.pdf',
    3145728,
    1
),
(
    'Implementación de Blockchain para la Verificación de Títulos Académicos en la UMSA',
    'Mamani Ticona, José Luis',
    'Dr. Vargas Cuentas, Natalia',
    2024,
    'Seguridad Informática',
    'blockchain, títulos, verificación, UMSA, criptografía',
    'Propuesta e implementación de un sistema basado en tecnología blockchain para garantizar la autenticidad e inmutabilidad de los títulos académicos emitidos por la UMSA, eliminando la posibilidad de falsificación.',
    'demo_tesis_mamani_2024.pdf',
    1572864,
    1
)
ON CONFLICT DO NOTHING;
