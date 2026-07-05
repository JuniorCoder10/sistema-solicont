# src/views/admin.py
# Vista del Módulo de Administración
# Permite gestionar usuarios del sistema y empresas acreedoras.
# Solo accesible para rol Administrador.


import streamlit as st
import pandas as pd
from src.database import (
    obtener_todos_los_usuarios,
    obtener_todas_las_empresas,
    insertar_empresa,
    actualizar_estado_usuario,
    eliminar_usuario,
)
from src.auth import (
    registrar_nuevo_usuario,
    es_administrador,
    obtener_usuario_actual,
    actualizar_datos_usuario,
    es_supervisor_o_admin,
)

ROLES    = ["Administrador", "Supervisor", "Gestor"]
CARGOS   = ["Administrador", "Supervisor", "Gestor de Cobranza",
            "Analista de Cobranza", "Coordinador"]
ESTADOS  = ["Activo", "Inactivo"]


def mostrar_admin():
    """Renderiza el módulo de administración general (solo Administradores y Supervisores)."""

    st.markdown("## ⚙️ Administración del Sistema")
    st.caption("Gestione usuarios, roles, accesos y empresas acreedoras.")

    if 'admin_mensaje_exito' in st.session_state:
        st.success(st.session_state.pop('admin_mensaje_exito'))
        st.balloons()

    # Verificar si el usuario tiene permisos mínimos (Supervisor o Administrador)
    if not es_supervisor_o_admin():
        usuario = obtener_usuario_actual()
        st.error(f"""
        🔒 **Acceso Restringido**

        Esta sección es exclusiva para **Administradores** y **Supervisores**.
        Tu rol actual es: **{usuario['rol']}**

        Comunícate con el administrador del sistema si necesitas acceso.
        """)
        return

    st.caption("Gestión de usuarios del sistema y empresas acreedoras.")

    if es_administrador():
        tab_usuarios, tab_nuevo_usuario, tab_empresas = st.tabs([
            "👥 Usuarios del Sistema",
            "➕ Registrar Usuario",
            "🏢 Empresas Acreedoras",
        ])

        with tab_usuarios:
            _listar_usuarios()

        with tab_nuevo_usuario:
            _formulario_nuevo_usuario()

        with tab_empresas:
            _gestionar_empresas()
    else:
        # Los supervisores solo ven la lista de gestores sin formularios de creación ni empresas
        _listar_usuarios()


def _listar_usuarios():
    """Lista todos los usuarios registrados con opciones de gestión."""

    st.subheader("👥 Usuarios del Sistema")

    usuarios = obtener_todos_los_usuarios()

    if not usuarios:
        st.info("No hay usuarios registrados.")
        return

    # Mostrar tabla de usuarios
    datos = []
    for u in usuarios:
        datos.append({
            'ID': u['id'],
            'Nombre': u['nombre'],
            'Usuario': u['usuario'],
            'Cargo': u['cargo'],
            'Rol': u['rol'],
            'Estado': u['estado'],
            'Registro': u['fecha_registro'],
        })

    df = pd.DataFrame(datos)
    st.dataframe(df, use_container_width=True, hide_index=True)

    if es_administrador():
        # Gestión y Edición de Usuario Seleccionado
        st.divider()
        st.subheader("⚙️ Gestión y Edición de Trabajador")

        opciones = {f"{u['nombre']} ({u['usuario']}) — {u['rol']}": u['id'] for u in usuarios}
        usuario_sel = st.selectbox("Seleccionar trabajador para gestionar:", list(opciones.keys()), key="sel_usr_adm")
        id_usuario  = opciones[usuario_sel]

        # Encontrar los detalles del usuario seleccionado
        usuario_detalles = next((u for u in usuarios if u['id'] == id_usuario), None)
        usuario_actual = obtener_usuario_actual()

        if usuario_detalles:
            # Fila de Estado del Usuario
            st.markdown(f"**Estado actual:** `{usuario_detalles['estado']}`")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Activar Usuario", use_container_width=True, key="act_usr"):
                    if id_usuario == usuario_actual['id']:
                        st.warning("No puedes modificar tu propio estado.")
                    else:
                        actualizar_estado_usuario(id_usuario, 'Activo')
                        st.success("Usuario activado.")
                        st.rerun()
            with col2:
                if st.button("❌ Desactivar Usuario", use_container_width=True, key="des_usr"):
                    if id_usuario == usuario_actual['id']:
                        st.warning("No puedes desactivar tu propia cuenta.")
                    else:
                        actualizar_estado_usuario(id_usuario, 'Inactivo')
                        st.warning("Usuario desactivado.")
                        st.rerun()

            st.markdown("<br>", unsafe_allow_html=True)

            # Formulario de Edición de Datos
            with st.expander("✏️ Editar Datos / Restablecer Contraseña", expanded=False):
                with st.form("form_editar_usuario", clear_on_submit=False):
                    col_n, col_u = st.columns(2)
                    with col_n:
                        nombre_edit = st.text_input("Nombre completo *", value=usuario_detalles['nombre'])
                    with col_u:
                        usuario_edit = st.text_input("Nombre de usuario *", value=usuario_detalles['usuario'],
                                                    help="Sin espacios. Ej: cmendoza")

                    col_c, col_r = st.columns(2)
                    with col_c:
                        cargo_index = CARGOS.index(usuario_detalles['cargo']) if usuario_detalles['cargo'] in CARGOS else 0
                        cargo_edit = st.selectbox("Cargo *", CARGOS, index=cargo_index)
                    with col_r:
                        rol_index = ROLES.index(usuario_detalles['rol']) if usuario_detalles['rol'] in ROLES else 0
                        rol_edit = st.selectbox("Rol del sistema *", ROLES, index=rol_index)

                    st.markdown("**🔑 Cambiar Contraseña (Opcional):**")
                    st.caption("Deje estos campos en blanco si no desea cambiar la contraseña.")
                    col_pass, col_conf = st.columns(2)
                    with col_pass:
                        contrasena_edit = st.text_input("Nueva Contraseña", type="password", placeholder="Mínimo 6 caracteres")
                    with col_conf:
                        confirmar_edit = st.text_input("Confirmar Nueva Contraseña", type="password")

                    guardar = st.form_submit_button("💾 Guardar Cambios", use_container_width=True)

                if guardar:
                    exito, msg = actualizar_datos_usuario(
                        id_usuario, nombre_edit, usuario_edit, cargo_edit, rol_edit,
                        contrasena_edit if contrasena_edit else None,
                        confirmar_edit if contrasena_edit else None
                    )
                    if exito:
                        st.success(f"✅ {msg}")
                        # Si el administrador se edita a sí mismo, actualizar la sesión actual para reflejar cambios
                        if id_usuario == usuario_actual['id']:
                            st.session_state['usuario_nombre'] = nombre_edit
                            st.session_state['usuario_login'] = usuario_edit
                            st.session_state['usuario_rol'] = rol_edit
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

            # Sección de Eliminación
            with st.expander("🗑️ Zona de Peligro: Eliminar Usuario", expanded=False):
                st.warning("⚠️ **Atención:** Esta acción es irreversible. El usuario será eliminado permanentemente del sistema.")
                if id_usuario == usuario_actual['id']:
                    st.error("No puedes eliminar tu propia cuenta de administrador.")
                else:
                    confirmar_eliminar = st.checkbox("Confirmo que deseo eliminar permanentemente a este trabajador.", key="chk_del_usr")
                    eliminar = st.button("🗑️ Eliminar Trabajador", type="primary", use_container_width=True, disabled=not confirmar_eliminar)
                    
                    if eliminar:
                        exito_del, msg_del = eliminar_usuario(id_usuario)
                        if exito_del:
                            st.success(f"✅ {msg_del}")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg_del}")


def _formulario_nuevo_usuario():
    """Formulario para registrar un nuevo usuario del sistema."""

    st.subheader("➕ Registrar Nuevo Usuario")

    with st.form("form_nuevo_usuario", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            nombre = st.text_input("Nombre completo *", placeholder="Carlos Mendoza")
        with col2:
            usuario = st.text_input("Nombre de usuario *", placeholder="cmendoza",
                                    help="Sin espacios. Ej: cmendoza, atorres")

        col3, col4 = st.columns(2)
        with col3:
            cargo = st.selectbox("Cargo *", CARGOS)
        with col4:
            rol = st.selectbox("Rol del sistema *", ROLES)

        col5, col6 = st.columns(2)
        with col5:
            contrasena = st.text_input("Contraseña *", type="password",
                                        placeholder="Mínimo 6 caracteres")
        with col6:
            confirmar = st.text_input("Confirmar contraseña *", type="password")

        enviado = st.form_submit_button("💾 Registrar Usuario", use_container_width=True)

    if enviado:
        exito, msg = registrar_nuevo_usuario(nombre, usuario, contrasena, confirmar, cargo, rol)
        if exito:
            st.session_state['admin_mensaje_exito'] = f"Usuario '{usuario}' registrado exitosamente."
            st.rerun()
        else:
            st.error(f"❌ {msg}")


def _gestionar_empresas():
    """Gestión de empresas acreedoras."""

    st.subheader("🏢 Empresas Acreedoras")
    st.caption("Empresas que entregan su cartera de deudores para cobranza.")

    # Listar empresas existentes
    empresas = obtener_todas_las_empresas()

    if empresas:
        datos = [dict(e) for e in empresas]
        df = pd.DataFrame(datos)
        cols = {
            'id': 'ID',
            'razon_social': 'Razón Social',
            'ruc': 'RUC',
            'contacto': 'Contacto',
            'telefono': 'Teléfono',
            'correo': 'Correo',
        }
        df_vis = df[[c for c in cols if c in df.columns]].rename(columns=cols)
        st.dataframe(df_vis, use_container_width=True, hide_index=True)
    else:
        st.info("No hay empresas acreedoras registradas.")

    # Formulario para registrar nueva empresa
    st.divider()
    st.subheader("➕ Registrar Nueva Empresa Acreedora")

    with st.form("form_nueva_empresa", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            razon_social = st.text_input("Razón Social *", placeholder="Banco Andino S.A.")
        with col2:
            ruc = st.text_input("RUC *", placeholder="20123456789", max_chars=11)

        col3, col4, col5 = st.columns(3)
        with col3:
            contacto = st.text_input("Nombre de Contacto", placeholder="María García")
        with col4:
            telefono = st.text_input("Teléfono", placeholder="01-3456789")
        with col5:
            correo_emp = st.text_input("Correo", placeholder="cartera@empresa.pe")

        enviado = st.form_submit_button("💾 Registrar Empresa", use_container_width=True)

    if enviado:
        if not razon_social or not ruc:
            st.error("❌ Razón Social y RUC son obligatorios.")
            return

        if len(ruc) != 11 or not ruc.isdigit():
            st.error("❌ El RUC debe tener exactamente 11 dígitos numéricos.")
            return

        exito, msg = insertar_empresa(razon_social, ruc, contacto, telefono, correo_emp)
        if exito:
            st.success(f"✅ {msg}")
            st.rerun()
        else:
            st.error(f"❌ {msg}")
