# src/database.py
# Módulo de base de datos SQLite para el Sistema de Cobranza
# Crea todas las tablas, administra conexiones y provee
# funciones CRUD reutilizables para cada entidad del sistema.

import sqlite3  # Librería nativa de Python para SQLite
import hashlib  # Para hashear contraseñas de forma segura
import os       # Para manipulación de rutas del sistema operativo

# RUTA DE LA BASE DE DATOS
# Se guarda en la carpeta raíz del proyecto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "solicont.db")

# FUNCIÓN: obtener_conexion
# Abre y retorna una conexión a la base de datos SQLite.
# Activa las claves foráneas (FOREIGN KEYS) para integridad
# referencial entre tablas.
# Retorno: objeto sqlite3.Connection
def obtener_conexion():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permite acceder a columnas por nombre
    conn.execute("PRAGMA foreign_keys = ON")  # Habilita llaves foráneas
    return conn

# FUNCIÓN: inicializar_base_de_datos
# Crea todas las tablas si no existen ya en la BD.
# Estructura normalizada en Tercera Forma Normal (3FN).
def inicializar_base_de_datos():
    conn = obtener_conexion()
    cursor = conn.cursor()
    # TABLA: usuarios
    # Almacena el personal del sistema con sus roles y credenciales
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre      TEXT    NOT NULL,          -- Nombre completo del trabajador
            usuario     TEXT    NOT NULL UNIQUE,   -- Nombre de usuario (login)
            contrasena  TEXT    NOT NULL,          -- Contraseña hasheada SHA-256
            cargo       TEXT,                      -- Cargo en la empresa (Ej: Gestor)
            rol         TEXT    NOT NULL           -- Administrador | Supervisor | Gestor
                        DEFAULT 'Gestor',
            estado      TEXT    NOT NULL           -- Activo | Inactivo
                        DEFAULT 'Activo',
            fecha_registro TEXT DEFAULT (datetime('now','localtime'))
        )
    """)
    # TABLA: empresas_acreedoras
    # Empresas que entregan su cartera de deudores para cobranza
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS empresas_acreedoras (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            razon_social TEXT   NOT NULL,           -- Nombre legal de la empresa
            ruc         TEXT    NOT NULL UNIQUE,    -- RUC de la empresa acreedora
            contacto    TEXT,                       -- Nombre de contacto
            telefono    TEXT,                       -- Teléfono de contacto
            correo      TEXT,                       -- Correo electrónico
            fecha_registro TEXT DEFAULT (datetime('now','localtime'))
        )
    """)
    # TABLA: clientes
    # Información básica del deudor o cliente a cobrar
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            dni_ruc         TEXT    NOT NULL UNIQUE, -- DNI o RUC del cliente
            nombres         TEXT    NOT NULL,         -- Nombres del cliente
            apellidos       TEXT    NOT NULL,         -- Apellidos del cliente
            fecha_nacimiento TEXT,                   -- Fecha de nacimiento
            direccion       TEXT,                    -- Dirección domiciliaria
            distrito        TEXT,                    -- Distrito de residencia
            provincia       TEXT,                    -- Provincia de residencia
            departamento    TEXT,                    -- Departamento de residencia
            telefono_fijo   TEXT,                    -- Número de teléfono fijo
            celular         TEXT,                    -- Número de celular
            correo          TEXT,                    -- Correo electrónico
            empresa_trabajo TEXT,                    -- Empresa donde labora
            estado          TEXT    NOT NULL         -- Activo | Inactivo
                            DEFAULT 'Activo',
            fecha_registro  TEXT    DEFAULT (datetime('now','localtime'))
        )
    """)
    # TABLA: deudas
    # Información de cada deuda asignada a un cliente
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS deudas (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente      INTEGER NOT NULL,        -- Referencia al cliente deudor
            id_empresa      INTEGER,                 -- Empresa acreedora
            tipo_deuda      TEXT    NOT NULL,        -- Préstamo | Tarjeta | Servicio | Otro
            fecha_vencimiento TEXT,                  -- Cuándo venció la deuda
            monto_original  REAL    NOT NULL,        -- Monto original de la deuda
            intereses       REAL    DEFAULT 0,       -- Intereses acumulados
            mora            REAL    DEFAULT 0,       -- Monto de mora
            monto_pendiente REAL    NOT NULL,        -- Total pendiente por cobrar
            estado          TEXT    NOT NULL         -- Pendiente | En negociación | Cancelada
                            DEFAULT 'Pendiente',
            fecha_registro  TEXT    DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (id_cliente) REFERENCES clientes(id),
            FOREIGN KEY (id_empresa) REFERENCES empresas_acreedoras(id)
        )
    """)
    # TABLA: gestiones_cobranza
    # Registro de cada contacto o intento de cobranza realizado
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gestiones_cobranza (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente      INTEGER NOT NULL,        -- Cliente al que se llamó
            fecha           TEXT    NOT NULL,        -- Fecha de la gestión
            hora            TEXT    NOT NULL,        -- Hora de la gestión
            gestor          TEXT    NOT NULL,        -- Nombre del gestor/cobrador
            medio_contacto  TEXT    NOT NULL,        -- Llamada | WhatsApp | SMS | Correo
            resultado       TEXT    NOT NULL,        -- No contesta | Promesa | Pago realizado...
            observaciones   TEXT,                    -- Notas adicionales de la gestión
            FOREIGN KEY (id_cliente) REFERENCES clientes(id)
        )
    """)
    # TABLA: compromisos_pago
    # Cuando el cliente promete realizar un pago en una fecha dada
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compromisos_pago (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente      INTEGER NOT NULL,        -- Cliente que prometió pagar
            id_gestion      INTEGER,                 -- Gestión de cobranza relacionada
            fecha_compromiso TEXT   NOT NULL,        -- Fecha en que se generó el compromiso
            monto_prometido  REAL   NOT NULL,        -- Monto que el cliente prometió pagar
            fecha_prometida  TEXT   NOT NULL,        -- Fecha en que el cliente pagará
            estado          TEXT    NOT NULL         -- Pendiente | Cumplido | Incumplido
                            DEFAULT 'Pendiente',
            FOREIGN KEY (id_cliente) REFERENCES clientes(id),
            FOREIGN KEY (id_gestion) REFERENCES gestiones_cobranza(id)
        )
    """)
    # TABLA: pagos
    # Registro de pagos efectivamente realizados por los clientes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pagos (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente      INTEGER NOT NULL,        -- Cliente que realizó el pago
            id_deuda        INTEGER NOT NULL,        -- Deuda a la que aplica el pago
            fecha_pago      TEXT    NOT NULL,        -- Fecha en que se realizó el pago
            monto           REAL    NOT NULL,        -- Monto pagado
            metodo_pago     TEXT    NOT NULL,        -- Efectivo | Transferencia | Yape | Plin
            comprobante     TEXT,                    -- Número de comprobante o referencia
            FOREIGN KEY (id_cliente) REFERENCES clientes(id),
            FOREIGN KEY (id_deuda)   REFERENCES deudas(id)
        )
    """)
    # TABLA: seguimientos
    # Para programar futuras llamadas o contactos con el cliente
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS seguimientos (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente      INTEGER NOT NULL,        -- Cliente a hacer seguimiento
            fecha_programada TEXT   NOT NULL,        -- Cuándo se debe contactar
            motivo          TEXT    NOT NULL,        -- Por qué se programa el seguimiento
            responsable     TEXT    NOT NULL,        -- Gestor encargado
            estado          TEXT    NOT NULL         -- Pendiente | Realizado | Cancelado
                            DEFAULT 'Pendiente',
            FOREIGN KEY (id_cliente) REFERENCES clientes(id)
        )
    """)
    # Migración de columnas adicionales para usuarios (correo, telefono, foto)
    cursor.execute("PRAGMA table_info(usuarios)")
    columnas = [col[1] for col in cursor.fetchall()]
    if 'correo' not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN correo TEXT")
    if 'telefono' not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN telefono TEXT")
    if 'foto' not in columnas:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN foto TEXT")

    # TABLA: evaluaciones_gestores
    # Guarda evaluaciones de habilidades blandas del personal (gestores)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluaciones_gestores (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            gestor_usuario  TEXT    NOT NULL UNIQUE,  -- Nombre de usuario del gestor
            empatia         REAL    DEFAULT 3.0,      -- Puntuación de 1 a 5
            negociacion     REAL    DEFAULT 3.0,      -- Puntuación de 1 a 5
            comunicacion    REAL    DEFAULT 3.0,      -- Puntuación de 1 a 5
            resolucion      REAL    DEFAULT 3.0,      -- Puntuación de 1 a 5
            asertividad     REAL    DEFAULT 3.0,      -- Puntuación de 1 a 5
            observaciones   TEXT,                     -- Notas del evaluador
            fecha_registro  TEXT    DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (gestor_usuario) REFERENCES usuarios(usuario) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()
    print("Base de datos inicializada correctamente.")
# FUNCIÓN: insertar_datos_semilla
# Inserta datos de ejemplo (seed) para que el sistema
# no aparezca vacío en la primera ejecución.
def insertar_datos_semilla():
    conn = obtener_conexion()
    cursor = conn.cursor()

    # Verificar si ya existen datos para no insertar duplicados
    cursor.execute("SELECT COUNT(*) FROM usuarios")
    cantidad = cursor.fetchone()[0]

    if cantidad == 0:
        # Hashear contraseña "admin123" para el administrador
        clave_admin = hashlib.sha256("admin123".encode()).hexdigest()
        clave_gestor = hashlib.sha256("gestor123".encode()).hexdigest()

        # Insertar usuarios de ejemplo
        cursor.executemany("""
            INSERT INTO usuarios (nombre, usuario, contrasena, cargo, rol)
            VALUES (?, ?, ?, ?, ?)
        """, [
            ("Carlos Mendoza", "admin", clave_admin, "Administrador", "Administrador"),
            ("Ana Torres", "atorres", clave_gestor, "Gestora de Cobranza", "Gestor"),
            ("Luis Quispe", "lquispe", clave_gestor, "Gestor Senior", "Supervisor"),
        ])

        # Insertar empresa acreedora de ejemplo
        cursor.execute("""
            INSERT INTO empresas_acreedoras (razon_social, ruc, contacto, telefono, correo)
            VALUES (?, ?, ?, ?, ?)
        """, ("Banco Andino S.A.", "20123456789", "María García", "01-3456789", "cartera@bancandino.pe"))

        cursor.execute("""
            INSERT INTO empresas_acreedoras (razon_social, ruc, contacto, telefono, correo)
            VALUES (?, ?, ?, ?, ?)
        """, ("Financiera Créditos Perú", "20987654321", "Pedro Salas", "01-9876543", "cobranza@creditosperu.pe"))

        # Insertar clientes de ejemplo
        clientes_ejemplo = [
            ("47856123", "Juan Pablo", "Ramírez López", "1985-03-15", "Av. Los Olivos 345",
             "Los Olivos", "Lima", "Lima", "01-5234567", "987654321", "jp.ramirez@gmail.com",
             "Empresa ABC S.A.", "Activo"),
            ("52369874", "María Elena", "Castillo Vega", "1990-07-22", "Jr. Las Flores 123",
             "San Martín de Porres", "Lima", "Lima", "", "962345678", "m.castillo@hotmail.com",
             "Independiente", "Activo"),
            ("36985214", "Roberto", "Huanca Mamani", "1978-11-30", "Calle Real 567",
             "Ate", "Lima", "Lima", "01-4563218", "951234567", "r.huanca@yahoo.com",
             "Constructora XYZ", "Activo"),
            ("48521369", "Patricia", "Flores Sánchez", "1992-05-10", "Av. Perú 890",
             "Callao", "Callao", "Callao", "", "975321456", "p.flores@gmail.com",
             "Tienda Propia", "Inactivo"),
        ]

        cursor.executemany("""
            INSERT INTO clientes (dni_ruc, nombres, apellidos, fecha_nacimiento, direccion,
                distrito, provincia, departamento, telefono_fijo, celular, correo,
                empresa_trabajo, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, clientes_ejemplo)

        # Insertar deudas de ejemplo
        deudas_ejemplo = [
            (1, 1, "Préstamo Personal", "2023-06-15", 5000.00, 750.00, 320.00, 6070.00, "Pendiente"),
            (2, 1, "Tarjeta de Crédito", "2023-09-01", 2800.00, 420.00, 180.00, 3400.00, "En negociación"),
            (3, 2, "Préstamo Personal", "2024-01-10", 8500.00, 1020.00, 560.00, 10080.00, "Pendiente"),
            (4, 2, "Servicio", "2023-12-31", 1200.00, 120.00, 90.00, 1410.00, "Cancelada"),
        ]

        cursor.executemany("""
            INSERT INTO deudas (id_cliente, id_empresa, tipo_deuda, fecha_vencimiento,
                monto_original, intereses, mora, monto_pendiente, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, deudas_ejemplo)

        # Insertar gestiones de ejemplo
        gestiones_ejemplo = [
            (1, "2024-01-15", "10:30", "atorres", "Llamada", "Promesa de pago",
             "Cliente indicó que pagará el 20 de enero"),
            (1, "2024-01-21", "14:00", "atorres", "Llamada", "No contesta",
             "Llamada sin respuesta, intentar más tarde"),
            (2, "2024-01-16", "11:15", "lquispe", "WhatsApp", "Requiere seguimiento",
             "Cliente solicita ampliación de plazo"),
            (3, "2024-01-18", "09:00", "atorres", "Llamada", "Rechaza deuda",
             "Cliente indica que ya pagó, verificar"),
        ]

        cursor.executemany("""
            INSERT INTO gestiones_cobranza (id_cliente, fecha, hora, gestor,
                medio_contacto, resultado, observaciones)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, gestiones_ejemplo)

        # Insertar compromiso de pago de ejemplo
        cursor.execute("""
            INSERT INTO compromisos_pago (id_cliente, id_gestion, fecha_compromiso,
                monto_prometido, fecha_prometida, estado)
            VALUES (1, 1, '2024-01-15', 500.00, '2024-01-20', 'Incumplido')
        """)

        # Insertar pago de ejemplo
        cursor.execute("""
            INSERT INTO pagos (id_cliente, id_deuda, fecha_pago, monto, metodo_pago, comprobante)
            VALUES (4, 4, '2024-01-10', 1410.00, 'Transferencia', 'TRF-2024-001')
        """)

        # Insertar seguimiento de ejemplo
        cursor.execute("""
            INSERT INTO seguimientos (id_cliente, fecha_programada, motivo, responsable, estado)
            VALUES (2, '2024-01-25', 'Verificar ampliación de plazo solicitada', 'lquispe', 'Pendiente')
        """)

        conn.commit()
        print("Datos semilla insertados correctamente.")

    conn.close()

# FUNCIONES CRUD: USUARIOS

def obtener_todos_los_usuarios():
    """Retorna todos los usuarios registrados en el sistema."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios ORDER BY nombre")
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_usuario_por_nombre(nombre_usuario):
    """Busca un usuario por su nombre de login (campo 'usuario')."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE usuario = ?", (nombre_usuario,))
    resultado = cursor.fetchone()
    conn.close()
    return resultado


def obtener_usuario_por_id(id_usuario):
    """Busca un usuario específico por su ID."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE id = ?", (id_usuario,))
    resultado = cursor.fetchone()
    conn.close()
    return resultado


def actualizar_perfil_usuario(id_usuario, correo, telefono, foto, contrasena_hash=None):
    """
    Actualiza la información del perfil del propio usuario.
    Permite cambiar correo, telefono, foto, y opcionalmente su contraseña.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        if contrasena_hash:
            cursor.execute("""
                UPDATE usuarios 
                SET correo = ?, telefono = ?, foto = ?, contrasena = ?
                WHERE id = ?
            """, (correo, telefono, foto, contrasena_hash, id_usuario))
        else:
            cursor.execute("""
                UPDATE usuarios 
                SET correo = ?, telefono = ?, foto = ?
                WHERE id = ?
            """, (correo, telefono, foto, id_usuario))
        conn.commit()
        return True, "Perfil actualizado correctamente."
    except sqlite3.Error as e:
        return False, f"Error en base de datos: {str(e)}"
    finally:
        conn.close()


def insertar_usuario(nombre, usuario, contrasena_hash, cargo, rol):
    """Registra un nuevo usuario en el sistema."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO usuarios (nombre, usuario, contrasena, cargo, rol)
            VALUES (?, ?, ?, ?, ?)
        """, (nombre, usuario, contrasena_hash, cargo, rol))
        conn.commit()
        return True, "Usuario registrado exitosamente."
    except sqlite3.IntegrityError:
        return False, "El nombre de usuario ya existe. Escoja otro."
    finally:
        conn.close()


def actualizar_estado_usuario(id_usuario, nuevo_estado):
    """Cambia el estado (Activo/Inactivo) de un usuario."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET estado = ? WHERE id = ?", (nuevo_estado, id_usuario))
    conn.commit()
    conn.close()


def actualizar_usuario(id_usuario, nombre, usuario, cargo, rol, contrasena_hash=None):
    """
    Actualiza los datos de un usuario existente.
    Si contrasena_hash es provisto, también actualiza su contraseña.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        if contrasena_hash:
            cursor.execute("""
                UPDATE usuarios 
                SET nombre = ?, usuario = ?, cargo = ?, rol = ?, contrasena = ?
                WHERE id = ?
            """, (nombre, usuario, cargo, rol, contrasena_hash, id_usuario))
        else:
            cursor.execute("""
                UPDATE usuarios 
                SET nombre = ?, usuario = ?, cargo = ?, rol = ?
                WHERE id = ?
            """, (nombre, usuario, cargo, rol, id_usuario))
        conn.commit()
        return True, "Datos de usuario actualizados correctamente."
    except sqlite3.IntegrityError:
        return False, "El nombre de usuario ya está registrado en otra cuenta."
    finally:
        conn.close()


def eliminar_usuario(id_usuario):
    """Elimina permanentemente un usuario de la base de datos."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM usuarios WHERE id = ?", (id_usuario,))
        conn.commit()
        return True, "Usuario eliminado permanentemente."
    except sqlite3.Error as e:
        return False, f"Error al eliminar usuario: {str(e)}"
    finally:
        conn.close()

# FUNCIONES CRUD: CLIENTES

def obtener_todos_los_clientes():
    """Retorna todos los clientes registrados."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes ORDER BY apellidos, nombres")
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_cliente_por_id(id_cliente):
    """Busca un cliente específico por su ID."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes WHERE id = ?", (id_cliente,))
    resultado = cursor.fetchone()
    conn.close()
    return resultado


def obtener_cliente_por_dni(dni_ruc):
    """Busca un cliente por su DNI o RUC (para verificar duplicados)."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes WHERE dni_ruc = ?", (dni_ruc,))
    resultado = cursor.fetchone()
    conn.close()
    return resultado


def insertar_cliente(dni_ruc, nombres, apellidos, fecha_nacimiento, direccion,
                     distrito, provincia, departamento, telefono_fijo,
                     celular, correo, empresa_trabajo, estado):
    """Registra un nuevo cliente en la base de datos."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO clientes (dni_ruc, nombres, apellidos, fecha_nacimiento, direccion,
                distrito, provincia, departamento, telefono_fijo, celular, correo,
                empresa_trabajo, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (dni_ruc, nombres, apellidos, fecha_nacimiento, direccion,
              distrito, provincia, departamento, telefono_fijo,
              celular, correo, empresa_trabajo, estado))
        conn.commit()
        return True, "Cliente registrado exitosamente."
    except sqlite3.IntegrityError:
        return False, f"Ya existe un cliente con el DNI/RUC: {dni_ruc}"
    finally:
        conn.close()


def actualizar_cliente(id_cliente, dni_ruc, nombres, apellidos, fecha_nacimiento,
                       direccion, distrito, provincia, departamento, telefono_fijo,
                       celular, correo, empresa_trabajo, estado):
    """Actualiza los datos de un cliente existente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE clientes SET
                dni_ruc=?, nombres=?, apellidos=?, fecha_nacimiento=?,
                direccion=?, distrito=?, provincia=?, departamento=?,
                telefono_fijo=?, celular=?, correo=?, empresa_trabajo=?, estado=?
            WHERE id=?
        """, (dni_ruc, nombres, apellidos, fecha_nacimiento, direccion,
              distrito, provincia, departamento, telefono_fijo,
              celular, correo, empresa_trabajo, estado, id_cliente))
        conn.commit()
        return True, "Cliente actualizado correctamente."
    except sqlite3.IntegrityError:
        return False, "El DNI/RUC ya está registrado en otro cliente."
    finally:
        conn.close()


def eliminar_cliente(id_cliente):
    """Elimina un cliente del sistema (solo si no tiene registros dependientes)."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM clientes WHERE id = ?", (id_cliente,))
        conn.commit()
        return True, "Cliente eliminado."
    except sqlite3.IntegrityError:
        return False, "No se puede eliminar: el cliente tiene registros asociados."
    finally:
        conn.close()

# FUNCIONES CRUD: EMPRESAS ACREEDORAS

def obtener_todas_las_empresas():
    """Retorna todas las empresas acreedoras registradas."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM empresas_acreedoras ORDER BY razon_social")
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def insertar_empresa(razon_social, ruc, contacto, telefono, correo):
    """Registra una nueva empresa acreedora."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO empresas_acreedoras (razon_social, ruc, contacto, telefono, correo)
            VALUES (?, ?, ?, ?, ?)
        """, (razon_social, ruc, contacto, telefono, correo))
        conn.commit()
        return True, "Empresa acreedora registrada exitosamente."
    except sqlite3.IntegrityError:
        return False, "Ya existe una empresa con ese RUC."
    finally:
        conn.close()
# FUNCIONES CRUD: DEUDAS

def obtener_deudas_por_cliente(id_cliente):
    """Retorna todas las deudas de un cliente específico."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT d.*, e.razon_social as empresa_nombre
        FROM deudas d
        LEFT JOIN empresas_acreedoras e ON d.id_empresa = e.id
        WHERE d.id_cliente = ?
        ORDER BY d.fecha_registro DESC
    """, (id_cliente,))
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_todas_las_deudas():
    """Retorna todas las deudas con información del cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT d.*, c.nombres || ' ' || c.apellidos AS cliente_nombre,
               c.dni_ruc, e.razon_social as empresa_nombre
        FROM deudas d
        JOIN clientes c ON d.id_cliente = c.id
        LEFT JOIN empresas_acreedoras e ON d.id_empresa = e.id
        ORDER BY d.monto_pendiente DESC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def insertar_deuda(id_cliente, id_empresa, tipo_deuda, fecha_vencimiento,
                   monto_original, intereses, mora, monto_pendiente, estado):
    """Registra una nueva deuda para un cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO deudas (id_cliente, id_empresa, tipo_deuda, fecha_vencimiento,
            monto_original, intereses, mora, monto_pendiente, estado)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (id_cliente, id_empresa, tipo_deuda, fecha_vencimiento,
          monto_original, intereses, mora, monto_pendiente, estado))
    conn.commit()
    conn.close()
    return True, "Deuda registrada exitosamente."


def actualizar_monto_pendiente(id_deuda, nuevo_monto, nuevo_estado):
    """Actualiza el saldo pendiente de una deuda (tras un pago)."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE deudas SET monto_pendiente = ?, estado = ?
        WHERE id = ?
    """, (nuevo_monto, nuevo_estado, id_deuda))
    conn.commit()
    conn.close()
# FUNCIONES CRUD: GESTIONES DE COBRANZA

def obtener_gestiones_por_cliente(id_cliente):
    """Retorna el historial de gestiones de un cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM gestiones_cobranza
        WHERE id_cliente = ?
        ORDER BY fecha DESC, hora DESC
    """, (id_cliente,))
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_todas_las_gestiones():
    """Retorna todas las gestiones con nombre del cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT g.*, c.nombres || ' ' || c.apellidos AS cliente_nombre, c.dni_ruc
        FROM gestiones_cobranza g
        JOIN clientes c ON g.id_cliente = c.id
        ORDER BY g.fecha DESC, g.hora DESC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def insertar_gestion(id_cliente, fecha, hora, gestor, medio_contacto, resultado, observaciones):
    """Registra una nueva gestión de cobranza."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO gestiones_cobranza (id_cliente, fecha, hora, gestor,
            medio_contacto, resultado, observaciones)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (id_cliente, fecha, hora, gestor, medio_contacto, resultado, observaciones))
    id_nuevo = cursor.lastrowid  # Obtener el ID de la gestión recién creada
    conn.commit()
    conn.close()
    return id_nuevo
# FUNCIONES CRUD: COMPROMISOS DE PAGO

def obtener_compromisos_por_cliente(id_cliente):
    """Retorna los compromisos de pago de un cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM compromisos_pago
        WHERE id_cliente = ?
        ORDER BY fecha_prometida ASC
    """, (id_cliente,))
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_todos_los_compromisos():
    """Retorna todos los compromisos con información del cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cp.*, c.nombres || ' ' || c.apellidos AS cliente_nombre,
               c.dni_ruc, c.celular
        FROM compromisos_pago cp
        JOIN clientes c ON cp.id_cliente = c.id
        ORDER BY cp.fecha_prometida ASC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def insertar_compromiso(id_cliente, id_gestion, fecha_compromiso,
                        monto_prometido, fecha_prometida, estado):
    """Registra un compromiso de pago del cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO compromisos_pago (id_cliente, id_gestion, fecha_compromiso,
            monto_prometido, fecha_prometida, estado)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (id_cliente, id_gestion, fecha_compromiso, monto_prometido, fecha_prometida, estado))
    conn.commit()
    conn.close()
    return True, "Compromiso de pago registrado."


def actualizar_estado_compromiso(id_compromiso, nuevo_estado):
    """Actualiza el estado de un compromiso (Cumplido/Incumplido)."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE compromisos_pago SET estado = ? WHERE id = ?",
                   (nuevo_estado, id_compromiso))
    conn.commit()
    conn.close()
# FUNCIONES CRUD: PAGOS

def obtener_pagos_por_cliente(id_cliente):
    """Retorna todos los pagos de un cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, d.tipo_deuda, d.monto_original
        FROM pagos p
        JOIN deudas d ON p.id_deuda = d.id
        WHERE p.id_cliente = ?
        ORDER BY p.fecha_pago DESC
    """, (id_cliente,))
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_todos_los_pagos():
    """Retorna todos los pagos con información del cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, c.nombres || ' ' || c.apellidos AS cliente_nombre,
               d.tipo_deuda, e.razon_social as empresa_nombre
        FROM pagos p
        JOIN clientes c ON p.id_cliente = c.id
        JOIN deudas d ON p.id_deuda = d.id
        LEFT JOIN empresas_acreedoras e ON d.id_empresa = e.id
        ORDER BY p.fecha_pago DESC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def insertar_pago(id_cliente, id_deuda, fecha_pago, monto, metodo_pago, comprobante):
    """Registra un pago realizado por el cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO pagos (id_cliente, id_deuda, fecha_pago, monto, metodo_pago, comprobante)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (id_cliente, id_deuda, fecha_pago, monto, metodo_pago, comprobante))
    conn.commit()
    conn.close()
    return True, "Pago registrado correctamente."
# FUNCIONES CRUD: SEGUIMIENTOS

def obtener_seguimientos_por_cliente(id_cliente):
    """Retorna los seguimientos programados para un cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM seguimientos
        WHERE id_cliente = ?
        ORDER BY fecha_programada ASC
    """, (id_cliente,))
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_todos_los_seguimientos():
    """Retorna todos los seguimientos con información del cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, c.nombres || ' ' || c.apellidos AS cliente_nombre,
               c.celular, c.dni_ruc
        FROM seguimientos s
        JOIN clientes c ON s.id_cliente = c.id
        ORDER BY s.fecha_programada ASC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def insertar_seguimiento(id_cliente, fecha_programada, motivo, responsable, estado):
    """Programa un nuevo seguimiento para un cliente."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO seguimientos (id_cliente, fecha_programada, motivo, responsable, estado)
        VALUES (?, ?, ?, ?, ?)
    """, (id_cliente, fecha_programada, motivo, responsable, estado))
    conn.commit()
    conn.close()
    return True, "Seguimiento programado exitosamente."


def actualizar_estado_seguimiento(id_seguimiento, nuevo_estado):
    """Actualiza el estado de un seguimiento (Realizado/Cancelado)."""
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("UPDATE seguimientos SET estado = ? WHERE id = ?",
                   (nuevo_estado, id_seguimiento))
    conn.commit()
    conn.close()

# FUNCIONES DE ESTADÍSTICAS (para el Dashboard)

def obtener_estadisticas_generales():
    """
    Retorna un diccionario con las métricas principales del sistema.
    Usa una sola conexión y varias consultas para eficiencia.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    estadisticas = {}

    # Total de clientes activos
    cursor.execute("SELECT COUNT(*) FROM clientes WHERE estado = 'Activo'")
    estadisticas['total_clientes'] = cursor.fetchone()[0]

    # Total de deudas activas (no canceladas)
    cursor.execute("SELECT COUNT(*) FROM deudas WHERE estado != 'Cancelada'")
    estadisticas['total_deudas_activas'] = cursor.fetchone()[0]

    # Monto total pendiente de recuperar
    cursor.execute("SELECT COALESCE(SUM(monto_pendiente), 0) FROM deudas WHERE estado != 'Cancelada'")
    estadisticas['monto_total_pendiente'] = cursor.fetchone()[0]

    # Total recuperado (suma de pagos)
    cursor.execute("SELECT COALESCE(SUM(monto), 0) FROM pagos")
    estadisticas['monto_recuperado'] = cursor.fetchone()[0]

    # Compromisos pendientes de vencer
    cursor.execute("SELECT COUNT(*) FROM compromisos_pago WHERE estado = 'Pendiente'")
    estadisticas['compromisos_pendientes'] = cursor.fetchone()[0]

    # Seguimientos programados para hoy
    cursor.execute("""
        SELECT COUNT(*) FROM seguimientos
        WHERE estado = 'Pendiente' AND fecha_programada <= date('now','localtime')
    """)
    estadisticas['seguimientos_hoy'] = cursor.fetchone()[0]

    # Gestiones realizadas hoy
    cursor.execute("""
        SELECT COUNT(*) FROM gestiones_cobranza
        WHERE fecha = date('now','localtime')
    """)
    estadisticas['gestiones_hoy'] = cursor.fetchone()[0]

    conn.close()
    return estadisticas


def obtener_recuperacion_mensual():
    """
    Retorna la recuperación de cartera agrupada por mes.
    Útil para gráficos de tendencia en el dashboard.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT strftime('%Y-%m', fecha_pago) AS mes,
               SUM(monto) AS total_recuperado
        FROM pagos
        GROUP BY mes
        ORDER BY mes ASC
        LIMIT 12
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_deudas_por_estado():
    """
    Retorna el conteo de deudas agrupadas por estado.
    Útil para gráficos de torta (pie chart).
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT estado, COUNT(*) AS cantidad, SUM(monto_pendiente) AS total
        FROM deudas
        GROUP BY estado
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_productividad_gestores():
    """
    Cuenta cuántas gestiones realizó cada gestor (para reportes de productividad).
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT gestor, COUNT(*) AS total_gestiones,
               SUM(CASE WHEN resultado = 'Promesa de pago' THEN 1 ELSE 0 END) AS promesas,
               SUM(CASE WHEN resultado = 'Pago realizado' THEN 1 ELSE 0 END) AS pagos_logrados
        FROM gestiones_cobranza
        GROUP BY gestor
        ORDER BY total_gestiones DESC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_clientes_morosos():
    """
    Retorna la lista de clientes con deudas en mora (estado Pendiente),
    ordenados por monto pendiente descendente.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.id, c.dni_ruc, c.nombres || ' ' || c.apellidos AS cliente_nombre,
               c.celular, SUM(d.monto_pendiente) AS total_pendiente,
               MAX(d.fecha_vencimiento) AS vencimiento_mas_reciente,
               COUNT(d.id) AS cantidad_deudas
        FROM clientes c
        JOIN deudas d ON c.id = d.id_cliente
        WHERE d.estado = 'Pendiente'
        GROUP BY c.id
        ORDER BY total_pendiente DESC
    """)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def registrar_log_actividad(usuario, accion):
    """Registra una acción en la bitácora de auditoría (logging de seguridad)."""
    import datetime
    import os
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        log_path = os.path.join(base_dir, "logs_actividad.txt")
        fecha_hora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{fecha_hora}] Usuario: {usuario} | Accion: {accion}\n")
    except Exception as e:
        print(f"Error al escribir log: {e}")


# ==========================================
# FUNCIONES CRUD Y REPORTES PARA GESTORES
# ==========================================

def obtener_resumen_detallado_gestores():
    """
    Retorna estadísticas consolidadas para cada gestor/usuario con rol pertinente.
    Para cada uno calcula: total de gestiones, compromisos generados, compromisos
    cumplidos, incumplidos, pendientes y monto total recuperado de compromisos pagados.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    
    # Esta consulta calcula las métricas por subconsultas para evitar duplicar
    # registros debido a relaciones uno a muchos entre gestiones y compromisos.
    consulta = """
        SELECT 
            u.id,
            u.nombre AS gestor_nombre,
            u.usuario AS gestor_usuario,
            u.cargo,
            u.rol,
            (
                SELECT COUNT(*) 
                FROM gestiones_cobranza g 
                WHERE g.gestor = u.usuario OR g.gestor = u.nombre
            ) AS total_gestiones,
            (
                SELECT COUNT(*) 
                FROM compromisos_pago cp 
                JOIN gestiones_cobranza g ON cp.id_gestion = g.id 
                WHERE g.gestor = u.usuario OR g.gestor = u.nombre
            ) AS total_compromisos,
            (
                SELECT COUNT(*) 
                FROM compromisos_pago cp 
                JOIN gestiones_cobranza g ON cp.id_gestion = g.id 
                WHERE (g.gestor = u.usuario OR g.gestor = u.nombre) AND cp.estado = 'Cumplido'
            ) AS compromisos_cumplidos,
            (
                SELECT COUNT(*) 
                FROM compromisos_pago cp 
                JOIN gestiones_cobranza g ON cp.id_gestion = g.id 
                WHERE (g.gestor = u.usuario OR g.gestor = u.nombre) AND cp.estado = 'Incumplido'
            ) AS compromisos_incumplidos,
            (
                SELECT COUNT(*) 
                FROM compromisos_pago cp 
                JOIN gestiones_cobranza g ON cp.id_gestion = g.id 
                WHERE (g.gestor = u.usuario OR g.gestor = u.nombre) AND cp.estado = 'Pendiente'
            ) AS compromisos_pendientes,
            (
                SELECT COALESCE(SUM(cp.monto_prometido), 0.0) 
                FROM compromisos_pago cp 
                JOIN gestiones_cobranza g ON cp.id_gestion = g.id 
                WHERE (g.gestor = u.usuario OR g.gestor = u.nombre) AND cp.estado = 'Cumplido'
            ) AS monto_recuperado
        FROM usuarios u
        WHERE u.rol IN ('Gestor', 'Supervisor', 'Administrador') AND u.estado = 'Activo'
        ORDER BY total_gestiones DESC
    """
    cursor.execute(consulta)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_llamadas_por_dia_gestores():
    """
    Retorna el número de llamadas realizadas por día por cada gestor activo.
    Solo considera gestiones donde el medio es 'Llamada'.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    consulta = """
        SELECT 
            g.fecha,
            u.nombre AS gestor_nombre,
            u.usuario AS gestor_usuario,
            COUNT(g.id) AS total_llamadas
        FROM gestiones_cobranza g
        JOIN usuarios u ON g.gestor = u.usuario OR g.gestor = u.nombre
        WHERE g.medio_contacto = 'Llamada' AND u.estado = 'Activo'
        GROUP BY g.fecha, u.usuario
        ORDER BY g.fecha ASC
    """
    cursor.execute(consulta)
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_clientes_mas_contactados_por_gestor(gestor_usuario_o_nombre, limite=8):
    """
    Retorna la lista de clientes con mayor número de gestiones realizadas
    por un gestor específico.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    consulta = """
        SELECT 
            c.dni_ruc,
            c.nombres || ' ' || c.apellidos AS cliente_nombre,
            c.celular,
            COUNT(g.id) AS cantidad_contactos,
            MAX(g.fecha || ' ' || g.hora) AS ultimo_contacto,
            (
                SELECT r.resultado 
                FROM gestiones_cobranza r 
                WHERE r.id_cliente = c.id AND (r.gestor = ? OR r.gestor = (SELECT nombre FROM usuarios WHERE usuario = ?))
                ORDER BY r.fecha DESC, r.hora DESC 
                LIMIT 1
            ) AS ultimo_resultado
        FROM gestiones_cobranza g
        JOIN clientes c ON g.id_cliente = c.id
        WHERE g.gestor = ? OR g.gestor = (SELECT nombre FROM usuarios WHERE usuario = ?)
        GROUP BY c.id
        ORDER BY cantidad_contactos DESC
        LIMIT ?
    """
    cursor.execute(consulta, (gestor_usuario_o_nombre, gestor_usuario_o_nombre, gestor_usuario_o_nombre, gestor_usuario_o_nombre, limite))
    resultado = cursor.fetchall()
    conn.close()
    return resultado


def obtener_evaluaciones_gestores():
    """
    Recupera todas las evaluaciones de habilidades blandas de los gestores.
    Retorna un diccionario mapeando el usuario del gestor a su registro de evaluación.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM evaluaciones_gestores")
    resultado = cursor.fetchall()
    conn.close()
    return {r['gestor_usuario']: dict(r) for r in resultado}


def guardar_evaluacion_gestor(gestor_usuario, empatia, negociacion, comunicacion, resolucion, asertividad, observaciones):
    """
    Registra o actualiza la evaluación de habilidades blandas de un gestor.
    Utiliza ON CONFLICT para inserción o actualización automática.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO evaluaciones_gestores 
            (gestor_usuario, empatia, negociacion, comunicacion, resolucion, asertividad, observaciones)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(gestor_usuario) DO UPDATE SET
                empatia = excluded.empatia,
                negociacion = excluded.negociacion,
                comunicacion = excluded.comunicacion,
                resolucion = excluded.resolucion,
                asertividad = excluded.asertividad,
                observaciones = excluded.observaciones,
                fecha_registro = datetime('now','localtime')
        """, (gestor_usuario, empatia, negociacion, comunicacion, resolucion, asertividad, observaciones))
        conn.commit()
        return True, "Evaluación de habilidades blandas guardada con éxito."
    except sqlite3.Error as e:
        return False, f"Error en base de datos al guardar evaluación: {str(e)}"
    finally:
        conn.close()
