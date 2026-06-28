# src/views/perfil.py
# Vista del Módulo "Mi Perfil"
# Permite a cualquier trabajador ver sus datos, cambiar su
# contraseña y actualizar información de contacto y foto.

import streamlit as st
import base64
from src.database import obtener_usuario_por_id
from src.auth import obtener_usuario_actual, actualizar_mi_perfil

def mostrar_perfil():
    """Renderiza la página de perfil personal del trabajador."""
    
    st.markdown("## 👤 Mi Perfil")
    st.caption("Administra tu información de contacto, foto de perfil y contraseña.")

    # Obtener el usuario de sesión y consultar la base de datos para datos frescos
    usuario_sesion = obtener_usuario_actual()
    usuario_db = obtener_usuario_por_id(usuario_sesion['id'])

    if not usuario_db:
        st.error("No se pudo cargar la información del usuario.")
        return

    # Convertir a diccionario
    u = dict(usuario_db)

    # Contenedor premium con columnas (Foto a la izquierda, información a la derecha)
    col_foto, col_info = st.columns([1, 2.5])

    with col_foto:
        st.markdown("<div style='text-align: center;'>", unsafe_allow_html=True)
        # Mostrar foto si existe, si no una por defecto
        if u.get('foto'):
            try:
                st.image(f"data:image/png;base64,{u['foto']}", use_container_width=True)
            except Exception:
                st.image("https://www.w3schools.com/howto/img_avatar.png", use_container_width=True)
        else:
            st.image("https://www.w3schools.com/howto/img_avatar.png", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Subidor de foto
        foto_subida = st.file_uploader("Subir foto (.png, .jpg)", type=["png", "jpg", "jpeg"], key="uploader_foto")

    with col_info:
        # Datos del trabajador (de solo lectura por seguridad)
        st.markdown(f"""
        <div style='background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); 
                     border-radius: 12px; padding: 1.5rem; margin-bottom: 1rem;'>
            <h3 style='margin: 0 0 1rem 0; color: #6366f1;'>{u['nombre']}</h3>
            <p style='margin: 0.3rem 0; color: #94a3b8;'><strong>Usuario de acceso:</strong> <code style='color: #818cf8;'>{u['usuario']}</code></p>
            <p style='margin: 0.3rem 0; color: #94a3b8;'><strong>Cargo actual:</strong> {u['cargo'] or 'No asignado'}</p>
            <p style='margin: 0.3rem 0; color: #94a3b8;'><strong>Rol de permisos:</strong> <span style='background: rgba(99,102,241,0.2); color: #818cf8; padding: 0.2rem 0.5rem; border-radius: 6px; font-size: 0.8rem; font-weight: 600;'>{u['rol']}</span></p>
        </div>
        """, unsafe_allow_html=True)

        # Formulario de actualización de datos editables
        with st.form("form_perfil", clear_on_submit=False):
            st.subheader("📝 Datos de Contacto")
            correo = st.text_input("Correo electrónico", value=u.get('correo') or "", placeholder="nombre@solicont.pe")
            telefono = st.text_input("Número de teléfono", value=u.get('telefono') or "", placeholder="987654321")

            st.divider()
            st.subheader("🔑 Cambiar Contraseña")
            st.caption("Completa estos campos únicamente si deseas cambiar tu contraseña actual.")
            col_p1, col_p2 = st.columns(2)
            with col_p1:
                pass_nueva = st.text_input("Nueva Contraseña", type="password", placeholder="Mínimo 6 caracteres")
            with col_p2:
                pass_conf = st.text_input("Confirmar Nueva Contraseña", type="password")

            actualizar = st.form_submit_button("💾 Guardar Datos del Perfil", use_container_width=True)

        if actualizar:
            # Procesar foto de perfil si se subió una nueva
            foto_base64 = u.get('foto') # Mantener la actual por defecto
            if foto_subida:
                try:
                    bytes_data = foto_subida.read()
                    foto_base64 = base64.b64encode(bytes_data).decode("utf-8")
                except Exception as e:
                    st.error(f"Error al procesar la foto: {str(e)}")
                    return

            # Validar y actualizar
            exito, msg = actualizar_mi_perfil(
                u['id'],
                correo.strip(),
                telefono.strip(),
                foto_base64,
                pass_nueva if pass_nueva else None,
                pass_conf if pass_nueva else None
            )

            if exito:
                st.success(f"✅ {msg}")
                # Refrescar nombre en sesión por si acaso
                st.rerun()
            else:
                st.error(f"❌ {msg}")
