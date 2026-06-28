# src/data_structures.py
# Módulo de Estructuras de Datos y Arreglos Paralelos
# Este módulo demuestra el uso de conceptos académicos de
# programación utilizando datos reales del sistema:
#
#   1. Arreglos Paralelos    : Varios arreglos alineados por índice
#   2. Estructuras Combinadas: Diccionarios anidados y listas
#   3. Funciones Reutilizables: Para conversión y análisis de datos

from src.database import (
    obtener_todos_los_clientes,
    obtener_todas_las_deudas,
    obtener_clientes_morosos,
    obtener_productividad_gestores,
)
# ESTRUCTURA: ArreglosParalelosClientes
# Convierte la lista de clientes (de SQLite) en
# conjuntos de arreglos paralelos donde cada índice representa
# el mismo cliente en todos los arreglos.
#
# Los arreglos paralelos son múltiples listas
# donde el elemento en la posición i de cada arreglo pertenece
# al mismo "registro". Es como una tabla pero sin usar matrices.
class ArreglosParalelosClientes:
    """
    Estructura de Arreglos Paralelos para almacenar datos de clientes.
    Cada posición i en todos los arreglos corresponde al mismo cliente.

    Uso típico:
        ap = ArreglosParalelosClientes()
        ap.cargar()
        print(ap.nombres[0], ap.montos_deuda[0])  # Mismo cliente
    """

    def __init__(self):
        # Arreglos paralelos: cada lista representa un "campo"
        # del cliente. Todos tienen el mismo tamaño y alineación.
        self.ids         = []   # Arreglo 1: IDs de clientes
        self.dni_rucs    = []   # Arreglo 2: DNI o RUC
        self.nombres     = []   # Arreglo 3: Nombres completos
        self.celulares   = []   # Arreglo 4: Números de celular
        self.estados     = []   # Arreglo 5: Estado (Activo/Inactivo)
        self.total_filas = 0    # Contador de cuántos registros hay

    def cargar(self):
        """
        Carga los datos de clientes desde la BD y los distribuye
        en los arreglos paralelos correspondientes.
        """
        clientes = obtener_todos_los_clientes()
        # Limpiar arreglos antes de recargar (por si se llama varias veces)
        self.ids.clear()
        self.dni_rucs.clear()
        self.nombres.clear()
        self.celulares.clear()
        self.estados.clear()

        # Recorrer cada cliente y asignar cada campo a su arreglo paralelo
        for cliente in clientes:
            self.ids.append(cliente['id'])
            self.dni_rucs.append(cliente['dni_ruc'])
            # Concatenar nombres y apellidos para el arreglo de nombres completos
            self.nombres.append(f"{cliente['nombres']} {cliente['apellidos']}")
            self.celulares.append(cliente['celular'])
            self.estados.append(cliente['estado'])

        self.total_filas = len(self.ids)  # Actualizar el contador
        return self

    def buscar_por_nombre(self, texto_busqueda):
        """
        Búsqueda lineal en el arreglo de nombres.
        Retorna una lista de índices que coinciden con la búsqueda.
        Demuestra la navegación por arreglos paralelos con índice compartido.
        """
        indices_encontrados = []
        texto_lower = texto_busqueda.lower()

        # Recorrer el arreglo de nombres buscando coincidencias parciales
        for i in range(self.total_filas):
            if texto_lower in self.nombres[i].lower():
                indices_encontrados.append(i)  # Guardar el índice encontrado

        return indices_encontrados

    def obtener_registro_por_indice(self, indice):
        """
        Retorna todos los datos de un cliente dado su índice.
        Muestra cómo los arreglos paralelos comparten el índice i.
        """
        if 0 <= indice < self.total_filas:
            # Cada arreglo en la misma posición pertenece al mismo cliente
            return {
                'id':      self.ids[indice],
                'dni_ruc': self.dni_rucs[indice],
                'nombre':  self.nombres[indice],
                'celular': self.celulares[indice],
                'estado':  self.estados[indice],
            }
        return None

    def intercambiar_posiciones(self, i, j):
        """
        Intercambia la posición i y j en TODOS los arreglos paralelos
        simultáneamente. Esto es crucial: si movemos un dato en un
        arreglo, debemos moverlo en TODOS para mantener la alineación.

        Concepto: En arreglos paralelos, el intercambio debe ser atómico
        (aplicarse a todos los arreglos al mismo tiempo).
        """
        # Intercambiar en cada arreglo de forma paralela
        self.ids[i],      self.ids[j]      = self.ids[j],      self.ids[i]
        self.dni_rucs[i], self.dni_rucs[j] = self.dni_rucs[j], self.dni_rucs[i]
        self.nombres[i],  self.nombres[j]  = self.nombres[j],  self.nombres[i]
        self.celulares[i],self.celulares[j]= self.celulares[j],self.celulares[i]
        self.estados[i],  self.estados[j]  = self.estados[j],  self.estados[i]

    def ordenar_burbuja_por_nombre(self):
        """
        Ordena todos los arreglos paralelos por nombre (A-Z) usando
        el algoritmo de Burbuja (Bubble Sort). Demuestra que al
        ordenar por un arreglo, todos los demás se reordenan igual.

        Complejidad: O(n²) — simple pero ilustrativo para aprendizaje.
        """
        n = self.total_filas
        # Recorrido exterior: n-1 pasadas
        for pasada in range(n - 1):
            # Recorrido interior: comparar e intercambiar adyacentes
            for i in range(n - 1 - pasada):
                if self.nombres[i] > self.nombres[i + 1]:
                    # Intercambiar en TODOS los arreglos (alineación paralela)
                    self.intercambiar_posiciones(i, i + 1)

# FUNCIÓN: convertir_a_dict_anidado
# Convierte la lista de deudas en un diccionario anidado
# donde la clave es el ID del cliente y el valor es una lista
# de sus deudas. Es una estructura combinada: dict + lista + dict.
#
#  Estructura Combinada (diccionario de listas
# de diccionarios) para organizar datos jerárquicamente en memoria.
def convertir_a_dict_anidado(lista_deudas):
    """
    Convierte una lista plana de deudas en un diccionario anidado:
    {
        id_cliente_1: [ {deuda1}, {deuda2} ],
        id_cliente_2: [ {deuda3} ],
        ...
    }
    Permite acceso O(1) a las deudas de un cliente específico.
    """
    # Diccionario que agrupará las deudas por ID de cliente
    deudas_por_cliente = {}

    for deuda in lista_deudas:
        id_cliente = deuda['id_cliente']  # Clave del diccionario externo

        # Si el cliente no existe aún en el diccionario, crear su lista
        if id_cliente not in deudas_por_cliente:
            deudas_por_cliente[id_cliente] = []

        # Agregar la deuda a la lista del cliente correspondiente
        deudas_por_cliente[id_cliente].append(dict(deuda))

    return deudas_por_cliente
# FUNCIÓN: generar_resumen_morosos_paralelo
# Genera arreglos paralelos con datos de clientes morosos
# para usar en el módulo de reportes con la técnica de arreglos
# paralelos pura (sin diccionarios), para mayor claridad académica.
def generar_resumen_morosos_paralelo():
    """
    Genera arreglos paralelos con la información de clientes morosos.
    Retorna una tupla de arreglos donde el índice i corresponde
    al mismo cliente en todos los arreglos.

    Retorna: (nombres, montos, cantidad_deudas, dias_vencimiento)
    """
    morosos = obtener_clientes_morosos()

    # Declarar los arreglos paralelos
    nombres           = []  # Arreglo 1: Nombre completo del moroso
    montos_pendientes = []  # Arreglo 2: Monto total pendiente
    cantidad_deudas   = []  # Arreglo 3: Cuántas deudas tiene
    celulares         = []  # Arreglo 4: Celular para contacto

    # Llenar arreglos paralelos con los datos de cada moroso
    for moroso in morosos:
        nombres.append(moroso['cliente_nombre'])
        montos_pendientes.append(moroso['total_pendiente'])
        cantidad_deudas.append(moroso['cantidad_deudas'])
        celulares.append(moroso['celular'])

    # Retornar los arreglos como una tupla nombrada (estructura combinada)
    return {
        'nombres':           nombres,
        'montos_pendientes': montos_pendientes,
        'cantidad_deudas':   cantidad_deudas,
        'celulares':         celulares,
        'total_registros':   len(nombres),
    }

# FUNCIÓN: calcular_estadisticas_deudas
# Calcula estadísticas básicas (suma, promedio, max, min)
# sobre los montos de deuda usando arreglos paralelos.
# Demuestra procesamiento en memoria sobre arreglos.
def calcular_estadisticas_deudas(montos):
    """
    Calcula estadísticas de un arreglo de montos numéricos.
    Implementado de forma manual (sin librerías externas) para
    fines académicos.

    Retorna un diccionario con: suma, promedio, máximo y mínimo.
    """
    # Validar que el arreglo no esté vacío
    if not montos:
        return {'suma': 0, 'promedio': 0, 'maximo': 0, 'minimo': 0}

    # Calcular suma de forma manual recorriendo el arreglo
    suma = 0
    for monto in montos:
        suma += monto  # Acumulador

    # Calcular promedio
    promedio = suma / len(montos)

    # Encontrar máximo y mínimo de forma manual
    maximo = montos[0]   # Asumir el primero como máximo inicial
    minimo = montos[0]   # Asumir el primero como mínimo inicial

    for monto in montos[1:]:  # Comparar desde el segundo elemento
        if monto > maximo:
            maximo = monto  # Actualizar máximo si encontramos uno mayor
        if monto < minimo:
            minimo = monto  # Actualizar mínimo si encontramos uno menor

    return {
        'suma':     round(suma, 2),
        'promedio': round(promedio, 2),
        'maximo':   round(maximo, 2),
        'minimo':   round(minimo, 2),
    }
# FUNCIÓN: agrupar_resultados_por_tipo
# Agrupa las gestiones de cobranza por resultado en
# un diccionario de contadores. Estructura combinada.
def agrupar_resultados_por_tipo(lista_gestiones):
    """
    Agrupa las gestiones por tipo de resultado (No contesta,
    Promesa de pago, etc.) y cuenta cuántas hay de cada tipo.

    Retorna un diccionario: {'Promesa de pago': 15, 'No contesta': 32, ...}
    """
    contadores = {}  # Estructura combinada: diccionario de contadores

    for gestion in lista_gestiones:
        resultado = gestion['resultado']  # Extraer el tipo de resultado

        # Si el resultado no está en el diccionario, inicializar en 0
        if resultado not in contadores:
            contadores[resultado] = 0

        # Incrementar el contador para ese tipo de resultado
        contadores[resultado] += 1

    return contadores
# FUNCIÓN: crear_tabla_resumen_gestores
# Crea una estructura de lista de tuplas con el resumen
# de productividad de cada gestor para mostrar en reportes.
# Las tuplas son inmutables (datos de solo lectura).
def crear_tabla_resumen_gestores():
    """
    Genera una lista de tuplas con la productividad de los gestores.
    Cada tupla es: (nombre_gestor, total_gestiones, promesas, pagos_logrados)

    Las tuplas son estructuras inmutables: perfectas para datos de reportes
    que no deben modificarse.
    """
    gestores_bd = obtener_productividad_gestores()

    # Lista de tuplas: estructura combinada (lista + tuplas)
    tabla_gestores = []

    for gestor in gestores_bd:
        # Crear una tupla con los datos del gestor (inmutable)
        tupla_gestor = (
            gestor['gestor'],           # Campo 0: nombre del gestor
            gestor['total_gestiones'],  # Campo 1: total de gestiones
            gestor['promesas'],         # Campo 2: promesas de pago logradas
            gestor['pagos_logrados'],   # Campo 3: pagos efectivamente realizados
        )
        tabla_gestores.append(tupla_gestor)

    return tabla_gestores
