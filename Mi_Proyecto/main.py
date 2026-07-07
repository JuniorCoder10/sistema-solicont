# main.py
# Punto de entrada principal del Sistema de Gestión de Cobranza
# de la empresa Solicont.
#
# Gestiona:
#   - Inicialización de la base de datos
#   - Pantalla de Login y Registro
#   - Navegación entre módulos del sistema
#   - Diseño visual premium con CSS personalizado
#
# Ejecutar con: streamlit run main.py

import streamlit as st    # Framework de interfaz web para Python

# Configuración de la página (DEBE ser la primera llamada de st)
st.set_page_config(
    page_title="Solicont — Sistema de Gestión de Cobranza",
    page_icon="💼",
    layout="wide",          # Diseño ancho para aprovechar la pantalla
    initial_sidebar_state="expanded",
)

# Importar módulos propios del sistema
from src.database import inicializar_base_de_datos, insertar_datos_semilla
from src.auth import (
    verificar_credenciales,
    iniciar_sesion,
    cerrar_sesion,
    esta_autenticado,
    registrar_nuevo_usuario,
    obtener_usuario_actual,
)

# Importar todas las vistas del sistema
from src.views.dashboard   import mostrar_dashboard
from src.views.clientes    import mostrar_clientes
from src.views.deudas      import mostrar_deudas
from src.views.cobranzas   import mostrar_cobranzas
from src.views.compromisos import mostrar_compromisos
from src.views.seguimientos import mostrar_seguimientos
from src.views.pagos       import mostrar_pagos
from src.views.reportes    import mostrar_reportes
from src.views.gestores    import mostrar_gestores
from src.views.admin       import mostrar_admin
from src.views.perfil      import mostrar_perfil

# FUNCIÓN: aplicar_estilos_css
# Propósito: Inyecta CSS personalizado para lograr el diseño
# premium de la aplicación (modo oscuro, glassmorphism, colores
# sofisticados y micro-animaciones).
def aplicar_estilos_css():
    """Aplica el diseño visual premium mediante CSS personalizado."""
    st.markdown("""
    <style>
    
       IMPORTAR TIPOGRAFÍA PREMIUM (Outfit de Google Fonts)
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

       VARIABLES DE COLOR (paleta oscura sofisticada)
       
    :root {
        --bg-primary:     #0f1117;
        --bg-secondary:   #1a1d2e;
        --bg-card:        rgba(255, 255, 255, 0.04);
        --border-color:   rgba(255, 255, 255, 0.08);
        --accent-primary: #6366f1;
        --accent-hover:   #818cf8;
        --accent-success: #10b981;
        --accent-warning: #f59e0b;
        --accent-danger:  #ef4444;
        --text-primary:   #e2e8f0;
        --text-secondary: #94a3b8;
        --text-muted:     #64748b;
    }
       FONDO GLOBAL Y TIPOGRAFÍA
      
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif !important;
        background-color: var(--bg-primary) !important;
        color: var(--text-primary) !important;
    }

    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

       BARRA LATERAL (Sidebar)
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1d2e 0%, #0f1117 100%) !important;
        border-right: 1px solid var(--border-color) !important;
    }

    [data-testid="stSidebar"] .stRadio > label {
        color: var(--text-secondary) !important;
        font-size: 0.8rem !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
    }

       BOTONES RADIO DE NAVEGACIÓN EN SIDEBAR
    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radio"] {
        background: transparent !important;
        border-radius: 10px !important;
        padding: 0.6rem 1rem !important;
        margin: 2px 0 !important;
        transition: all 0.2s ease !important;
        border: 1px solid transparent !important;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radio"]:hover {
        background: rgba(99, 102, 241, 0.12) !important;
        border-color: rgba(99, 102, 241, 0.3) !important;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] div[aria-checked="true"] {
        background: rgba(99, 102, 241, 0.2) !important;
        border-color: rgba(99, 102, 241, 0.5) !important;
    }

       TARJETAS DE MÉTRICAS (KPI Cards)
    [data-testid="stMetric"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 16px !important;
        padding: 1.2rem 1.5rem !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease !important;
        backdrop-filter: blur(10px) !important;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 30px rgba(99, 102, 241, 0.15) !important;
        border-color: rgba(99, 102, 241, 0.35) !important;
    }

    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-size: 0.8rem !important;
        font-weight: 500 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    [data-testid="stMetricValue"] {
        color: var(--text-primary) !important;
        font-size: 1.6rem !important;
        font-weight: 700 !important;
    }

       BOTONES PRINCIPALES
    [data-testid="stFormSubmitButton"] button,
    .stButton > button {
        background: linear-gradient(135deg, var(--accent-primary), #8b5cf6) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        letter-spacing: 0.03em !important;
        padding: 0.6rem 1.5rem !important;
        transition: all 0.25s ease !important;
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3) !important;
    }

    [data-testid="stFormSubmitButton"] button:hover,
    .stButton > button:hover {
        background: linear-gradient(135deg, var(--accent-hover), #a78bfa) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(99, 102, 241, 0.45) !important;
    }

    /* BOTÓN DE CERRAR SESIÓN EN SIDEBAR (LETRAS NEGRAS) */
    [data-testid="stSidebar"] .stButton > button {
        background: #f8fafc !important;
        color: #0f1117 !important;
        border: 1px solid rgba(0, 0, 0, 0.15) !important;
        box-shadow: none !important;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background: #e2e8f0 !important;
        color: #000000 !important;
        transform: none !important;
        box-shadow: none !important;
    }

       CAMPOS DE ENTRADA (Inputs, Selectbox, Textarea)
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: #ffffff !important;
        border: 1px solid var(--border-color) !important;
        border-radius: 10px !important;
        color: #000000 !important;
        padding: 0.5rem 0.75rem !important;
        transition: border-color 0.2s ease !important;
    }

    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--accent-primary) !important;
        box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2) !important;
    }

       TABLAS Y DATAFRAMES
    [data-testid="stDataFrame"] {
        border-radius: 12px !important;
        overflow: hidden !important;
        border: 1px solid var(--border-color) !important;
    }
       PESTAÑAS (Tabs)
    [data-testid="stTabs"] [role="tablist"] {
        background: var(--bg-card) !important;
        border-radius: 12px !important;
        padding: 4px !important;
        border: 1px solid var(--border-color) !important;
        gap: 4px !important;
    }

    [data-testid="stTabs"] button[role="tab"] {
        border-radius: 8px !important;
        color: var(--text-secondary) !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
    }

    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        background: var(--accent-primary) !important;
        color: white !important;
        box-shadow: 0 2px 8px rgba(99, 102, 241, 0.4) !important;
    }
       MENSAJES DE ALERTA (info, success, warning, error)
    [data-testid="stAlert"] {
        border-radius: 12px !important;
        border: none !important;
        backdrop-filter: blur(8px) !important;
    }
       DIVISOR (divider)
    hr {
        border-color: var(--border-color) !important;
        margin: 1.5rem 0 !important;
    }
       TÍTULO DE SECCIÓN
    h1, h2, h3 {
        color: var(--text-primary) !important;
        font-weight: 700 !important;
    }
       LOGO / MARCA DEL SISTEMA EN SIDEBAR
    .sidebar-logo {
        text-align: center;
        padding: 1.5rem 1rem 1rem 1rem;
        border-bottom: 1px solid var(--border-color);
        margin-bottom: 1rem;
    }

    .sidebar-logo h1 {
        font-size: 1.4rem !important;
        font-weight: 800 !important;
        background: linear-gradient(135deg, #6366f1, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 !important;
    }

    .sidebar-logo p {
        color: var(--text-muted) !important;
        font-size: 0.7rem !important;
        margin: 0.3rem 0 0 0 !important;
        letter-spacing: 0.1em;
        text-transform: uppercase;
    }
       ESTILOS DE LA PANTALLA DE LOGIN
    .login-container {
        max-width: 440px;
        margin: 0 auto;
        padding: 2.5rem;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 24px;
        backdrop-filter: blur(20px);
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
    }

    .login-title {
        text-align: center;
        font-size: 1.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #6366f1, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.3rem;
    }

    .login-subtitle {
        text-align: center;
        color: var(--text-muted);
        font-size: 0.85rem;
        margin-bottom: 1.5rem;
    }
    </style>
    """, unsafe_allow_html=True)

# FUNCIÓN: mostrar_pantalla_login
# Muestra la pantalla de inicio de sesión o registro.
def mostrar_pantalla_login():
    """Renderiza la pantalla de login con pestañas de inicio de sesión y registro."""

    # Centrar el formulario usando columnas vacías laterales
    col_izq, col_centro, col_der = st.columns([1, 1.5, 1])

    with col_centro:
        # Inyectar estilos específicos para el login corporativo de Solicont
        st.markdown("""
        <style>
        /* Estilos específicos para el formulario de login */
        [data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.95) !important;
            border: 1px solid rgba(34, 46, 86, 0.2) !important;
            border-radius: 20px !important;
            padding: 2.5rem !important;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.3) !important;
        }
        /* Color de las etiquetas de campo en fondo blanco */
        [data-testid="stForm"] label {
            color: #1e293b !important;
            font-weight: 600 !important;
        }
        /* Botón de ingreso con estilo corporativo de Solicont (Azul y Teal) */
        [data-testid="stForm"] button {
            background: linear-gradient(135deg, #222E56, #2B3357) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            padding: 0.75rem 1.5rem !important;
            box-shadow: 0 4px 15px rgba(34, 46, 86, 0.3) !important;
            transition: all 0.3s ease !important;
        }
        [data-testid="stForm"] button:hover {
            background: linear-gradient(135deg, #26CDA4, #1f9e7f) !important;
            box-shadow: 0 6px 20px rgba(38, 205, 164, 0.4) !important;
            transform: translateY(-2px) !important;
        }
        /* Credenciales de prueba en caja elegante */
        .credenciales-box {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 12px;
            padding: 1rem;
            margin-top: 1.5rem;
            border: 1px solid rgba(34, 46, 86, 0.15);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
        }
        .credenciales-box p {
            margin: 0 !important;
            color: #334155 !important;
        }
        </style>
        """, unsafe_allow_html=True)

        # Encabezado visual del sistema con el logo original de Solicont
        st.markdown("""
        <div style='text-align: center; padding: 2rem 0 1.5rem 0;'>
            <img src='https://solicont.com/images/logo_Solicont.png' alt='Solicont Logo' style='max-width: 280px; margin-bottom: 1rem;'>
            <h2 style='color: #ffffff !important; font-size: 1.4rem; font-weight: 700; margin: 0; letter-spacing: 0.05em;'>
                SOLUCIONES FINANCIERAS CONTACT
            </h2>
            <p style='color: #26CDA4; font-size: 0.8rem; margin: 0.4rem 0 0 0;
                      letter-spacing: 0.08em; text-transform: uppercase; font-weight: 700;'>
                Sistema de Gestión de Cobranza
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Contenedor del formulario con estilo glassmorphism
        with st.container():
            st.markdown("<br>", unsafe_allow_html=True)

            with st.form("form_login", clear_on_submit=False):
                usuario = st.text_input(
                    "Usuario", placeholder="Ingrese su usuario",
                    help="Usuarios de prueba: admin | atorres | lquispe"
                )
                contrasena = st.text_input(
                    "Contraseña", type="password", placeholder="Ingrese su contraseña"
                )
                st.markdown("<br>", unsafe_allow_html=True)
                ingresar = st.form_submit_button(
                    "🔑 Ingresar al Sistema", use_container_width=True
                )

            if ingresar:
                if not usuario or not contrasena:
                    st.error("❌ Por favor, ingrese su usuario y contraseña.")
                else:
                    resultado = verificar_credenciales(usuario, contrasena)
                    if resultado == "inactivo":
                        st.error("⛔ Tu cuenta está desactivada. Contacta al administrador.")
                    elif resultado:
                        iniciar_sesion(resultado)
                        st.rerun()  # Recargar para mostrar el sistema
                    else:
                        st.error("❌ Usuario o contraseña incorrectos.")


# FUNCIÓN: mostrar_barra_lateral
# Construye el menú lateral de navegación del sistema.
# Muestra el logo, nombre del usuario, menú de módulos y botón de cerrar sesión.
def mostrar_barra_lateral():
    """Renderiza la barra lateral con navegación y datos del usuario."""

    usuario = obtener_usuario_actual()

    with st.sidebar:
        # Logo del sistema corporativo en barra lateral
        st.markdown("""
        <div class='sidebar-logo'>
            <img src='https://solicont.com/images/logo_Solicont.png' alt='Solicont Logo' style='max-width: 100%; height: auto; margin-bottom: 0.5rem;'>
            <p style='color: #64748b; font-size: 0.65rem; margin: 0.2rem 0 0 0; letter-spacing: 0.08em; text-transform: uppercase;'>
                Gestión de Cobranza
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Información del usuario logueado
        st.markdown(f"""
        <div style='padding: 0.8rem 1rem; background: rgba(99,102,241,0.1);
                     border-radius: 12px; margin-bottom: 1rem;
                     border: 1px solid rgba(99,102,241,0.2);'>
            <p style='margin: 0; color: #e2e8f0; font-weight: 600; font-size: 0.9rem;'>
                👤 {usuario['nombre']}
            </p>
            <p style='margin: 0.2rem 0 0 0; color: #6366f1; font-size: 0.75rem; font-weight: 500;'>
                {usuario['rol']}
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Menú de navegación principal
        st.markdown("<p style='color: #64748b; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em; margin: 0 0 0.5rem 0;'>Navegación</p>", unsafe_allow_html=True)

        # Definir los módulos del menú con sus íconos de forma dinámica según el rol
        opciones_menu = {
            "🏠  Dashboard":              "Dashboard",
            "👥  Clientes":               "Clientes",
            "💳  Deudas":                 "Deudas",
            "📞  Cobranzas":              "Cobranzas",
            "🤝  Compromisos de Pago":    "Compromisos",
            "📅  Seguimientos":           "Seguimientos",
            "💰  Pagos":                  "Pagos",
        }

        # Supervisor / Coordinador y Administrador pueden ver Reportes y Administración
        if usuario['rol'] in ['Administrador', 'Supervisor']:
            opciones_menu["📊  Reportes"] = "Reportes"
            opciones_menu["👥  Gestores"] = "Gestores"
            opciones_menu["⚙️  Administración"] = "Admin"

        # Todos los usuarios pueden ver su propio perfil
        opciones_menu["👤  Mi Perfil"] = "Perfil"

        # Inicializar la página actual en el estado de sesión
        if 'pagina_actual' not in st.session_state:
            st.session_state['pagina_actual'] = "Dashboard"

        # Obtener el índice actual de forma segura para evitar index errors si cambia de rol
        pagina_act = st.session_state.get('pagina_actual', 'Dashboard')
        index_sel = list(opciones_menu.values()).index(pagina_act) if pagina_act in opciones_menu.values() else 0

        # Renderizar el menú como botones de radio
        pagina_sel = st.radio(
            "Módulos del sistema:",
            list(opciones_menu.keys()),
            index=index_sel,
            label_visibility="collapsed",
        )
        st.session_state['pagina_actual'] = opciones_menu[pagina_sel]

        # Separador y botón de cerrar sesión
        st.divider()
        if st.button("🚪 Cerrar Sesión", use_container_width=True, type="secondary"):
            cerrar_sesion()
            st.rerun()

        # Pie de página del sidebar
        st.markdown("""
        <div style='text-align: center; padding: 1rem 0; color: #334155; font-size: 0.7rem;'>
            Solicont v1.0 © 2024
        </div>
        """, unsafe_allow_html=True)

    return st.session_state['pagina_actual']

# FUNCIÓN: enrutar_pagina
# Redirige al módulo correcto según la página seleccionada.
# Funciona como un router de navegación (patrón de diseño).
def enrutar_pagina(pagina):
    """
    Enruta la navegación al módulo correspondiente.
    Usa un diccionario de funciones (estructura combinada) en lugar
    de múltiples if-elif para demostrar datos estructurados.
    """
    # Diccionario de funciones: clave → función del módulo
    # Esta es una estructura combinada: diccionario de callables (funciones)
    rutas = {
        "Dashboard":    mostrar_dashboard,
        "Clientes":     mostrar_clientes,
        "Deudas":       mostrar_deudas,
        "Cobranzas":    mostrar_cobranzas,
        "Compromisos":  mostrar_compromisos,
        "Seguimientos": mostrar_seguimientos,
        "Pagos":        mostrar_pagos,
        "Reportes":     mostrar_reportes,
        "Gestores":     mostrar_gestores,
        "Admin":        mostrar_admin,
        "Perfil":       mostrar_perfil,
    }

    # Obtener la función correspondiente y ejecutarla
    funcion_pagina = rutas.get(pagina, mostrar_dashboard)
    funcion_pagina()  # Llamar a la función del módulo

# FUNCIÓN PRINCIPAL: main
# Función principal de la aplicación.
# Controla el flujo completo: inicialización, autenticación y
# navegación del sistema.
def main():
    """
    Punto de entrada principal del sistema.
    Ejecuta el flujo completo de la aplicación:
    1. Aplica estilos CSS premium
    2. Inicializa la base de datos
    3. Verifica si hay sesión activa
    4. Muestra login o el sistema según corresponda
    """
    # Paso 1: Aplicar estilos visuales premium
    aplicar_estilos_css()

    # Paso 2: Inicializar la base de datos y datos semilla
    # (Solo crea las tablas y datos si no existen)
    inicializar_base_de_datos()
    insertar_datos_semilla()

    # Paso 3: Verificar autenticación
    if not esta_autenticado():
        # Inyectar fondo corporativo de la página de Solicont para el Login
        st.markdown("""
        <style>
        .stApp {
            background-image: linear-gradient(rgba(34, 46, 86, 0.85), rgba(43, 51, 87, 0.85)), url('https://solicont.com/images/fondoSolicont.jpg') !important;
            background-size: cover !important;
            background-position: center !important;
            background-attachment: fixed !important;
        }
        </style>
        """, unsafe_allow_html=True)
        # Mostrar pantalla de login si no hay sesión activa
        mostrar_pantalla_login()
    else:
        # Mostrar el sistema completo si hay sesión activa
        pagina_actual = mostrar_barra_lateral()  # Renderizar menú lateral
        enrutar_pagina(pagina_actual)            # Mostrar el módulo seleccionado

# PUNTO DE ENTRADA DEL SCRIPT
# Este bloque se ejecuta cuando el archivo se llama directamente:
#   streamlit run main.py
if __name__ == "__main__":
    main()
