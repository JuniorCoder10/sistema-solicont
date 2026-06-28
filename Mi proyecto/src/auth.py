# src/auth.py
# Módulo de autenticación y gestión de sesiones de usuario

import hashlib          # Para crear hashes seguros de contraseñas
import streamlit as st  # Para manejar el estado de sesión (session_state)
from src.database import (
    obtener_usuario_por_nombre,
    insertar_usuario,
    actualizar_usuario,
    obtener_usuario_por_id,
    actualizar_perfil_usuario,
)
# FUNCIÓN: hashear_contrasena
# Convierte una contraseña en texto plano a un hash
# SHA-256 de 64 caracteres. NUNCA guardamos contraseñas en texto.
# Parámetro: contrasena (str) - la contraseña ingresada por el usuario
# Retorno: str - el hash hexadecimal de la contraseña
def hashear_contrasena(contrasena):
    """
    Genera el hash SHA-256 de una contraseña.
    Ejemplo: "admin123" -> "d82..."
    """
    return hashlib.sha256(contrasena.encode('utf-8')).hexdigest()

# FUNCIÓN: verificar_credenciales
# Comprueba si el usuario y contraseña son válidos.
# Busca al usuario en la BD y compara el hash de la contraseña.
# Parámetros: usuario (str), contrasena (str)
# Retorno: dict con datos del usuario si es válido, None si no
def verificar_credenciales(usuario, contrasena):
    """
    Verifica si las credenciales de login son correctas.
    Retorna los datos del usuario si son válidas, o None si no.
    """
    # Buscar el usuario en la base de datos
    datos_usuario = obtener_usuario_por_nombre(usuario)

    if datos_usuario is None:
        return None  # El usuario no existe

    # Comparar la contraseña ingresada (hasheada) con la guardada en BD
    hash_ingresado = hashear_contrasena(contrasena)
    if hash_ingresado == datos_usuario['contrasena']:
        # Verificar que el usuario esté activo
        if datos_usuario['estado'] == 'Activo':
            return dict(datos_usuario)  # Login exitoso
        else:
            return "inactivo"  # Usuario desactivado por administrador
    return None  # Contraseña incorrecta

# FUNCIÓN: iniciar_sesion
#  Guarda los datos del usuario en el estado de sesión
# de Streamlit para mantener el login durante la navegación.
# Parámetro: datos_usuario (dict) - datos del usuario autenticado
def iniciar_sesion(datos_usuario):
    """
    Almacena los datos del usuario en la sesión de Streamlit.
    Esto permite saber quién está logueado en todas las páginas.
    """
    st.session_state['autenticado'] = True
    st.session_state['usuario_id']  = datos_usuario['id']
    st.session_state['usuario_nombre'] = datos_usuario['nombre']
    st.session_state['usuario_login']  = datos_usuario['usuario']
    st.session_state['usuario_rol']    = datos_usuario['rol']

# FUNCIÓN: cerrar_sesion
# Elimina todos los datos de sesión para hacer logout.
def cerrar_sesion():
    """Cierra la sesión del usuario limpiando el estado de Streamlit."""
    claves_a_eliminar = ['autenticado', 'usuario_id', 'usuario_nombre',
                         'usuario_login', 'usuario_rol', 'pagina_actual']
    for clave in claves_a_eliminar:
        if clave in st.session_state:
            del st.session_state[clave]

# FUNCIÓN: esta_autenticado
# Verifica si hay un usuario con sesión activa.
# Retorno: bool - True si está autenticado, False si no
def esta_autenticado():
    """Retorna True si hay un usuario logueado en la sesión actual."""
    return st.session_state.get('autenticado', False)

# FUNCIÓN: obtener_usuario_actual
# Retorna los datos del usuario con sesión activa.
# Retorno: dict con nombre, login y rol del usuario actual
def obtener_usuario_actual():
    """Retorna un diccionario con los datos del usuario en sesión."""
    return {
        'id':     st.session_state.get('usuario_id'),
        'nombre': st.session_state.get('usuario_nombre', 'Desconocido'),
        'login':  st.session_state.get('usuario_login', ''),
        'rol':    st.session_state.get('usuario_rol', 'Gestor'),
    }
# FUNCIÓN: registrar_nuevo_usuario
# Valida y registra un nuevo usuario en el sistema.
# Aplica validaciones antes de llamar a la función de la BD.
def registrar_nuevo_usuario(nombre, usuario, contrasena, confirmar, cargo, rol):
    """
    Valida y crea un nuevo usuario en el sistema.
    Retorna (True/False, mensaje de resultado).
    """
    # Validaciones de campos obligatorios
    if not nombre or not usuario or not contrasena:
        return False, "Todos los campos obligatorios deben estar llenos."

    # Validar que el nombre de usuario no tenga espacios
    if ' ' in usuario:
        return False, "El nombre de usuario no puede contener espacios."

    # Validar longitud mínima de contraseña
    if len(contrasena) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres."

    # Verificar que las contraseñas coincidan
    if contrasena != confirmar:
        return False, "Las contraseñas no coinciden."

    # Hashear la contraseña antes de guardar
    clave_hash = hashear_contrasena(contrasena)

    # Llamar a la función de inserción en la base de datos
    return insertar_usuario(nombre, usuario, clave_hash, cargo, rol)


def actualizar_datos_usuario(id_usuario, nombre, usuario, cargo, rol, contrasena=None, confirmar=None):
    """
    Valida y actualiza un usuario existente en el sistema.
    Si contrasena es provisto, también la actualiza tras validarla.
    Retorna (True/False, mensaje de resultado).
    """
    # Validaciones de campos obligatorios
    if not nombre or not usuario:
        return False, "Los campos Nombre y Usuario son obligatorios."

    # Validar que el nombre de usuario no tenga espacios
    if ' ' in usuario:
        return False, "El nombre de usuario no puede contener espacios."

    # Si se especificó contraseña, validarla
    clave_hash = None
    if contrasena:
        if len(contrasena) < 6:
            return False, "La contraseña debe tener al menos 6 caracteres."
        if contrasena != confirmar:
            return False, "Las contraseñas no coinciden."
        clave_hash = hashear_contrasena(contrasena)

    # Llamar a la función de actualización en la base de datos
    return actualizar_usuario(id_usuario, nombre, usuario, cargo, rol, clave_hash)


def actualizar_mi_perfil(id_usuario, correo, telefono, foto, contrasena=None, confirmar=None):
    """
    Valida y actualiza los datos de perfil de un trabajador.
    Permite cambiar correo, telefono, foto, y opcionalmente su contraseña.
    Retorna (True/False, mensaje de resultado).
    """
    # Si se especificó contraseña, validarla
    clave_hash = None
    if contrasena:
        if len(contrasena) < 6:
            return False, "La nueva contraseña debe tener al menos 6 caracteres."
        if contrasena != confirmar:
            return False, "Las contraseñas no coinciden."
        clave_hash = hashear_contrasena(contrasena)

    # Llamar a la base de datos para guardar la información
    return actualizar_perfil_usuario(id_usuario, correo, telefono, foto, clave_hash)

# FUNCIÓN: es_administrador
# Verifica si el usuario actual tiene rol de Administrador.
# Útil para proteger secciones del sistema (RBAC básico).
def es_administrador():
    """Retorna True si el usuario actual es Administrador."""
    return st.session_state.get('usuario_rol') == 'Administrador'


def es_supervisor_o_admin():
    """Retorna True si el usuario es Supervisor o Administrador."""
    rol = st.session_state.get('usuario_rol', '')
    return rol in ['Administrador', 'Supervisor']
