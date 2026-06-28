# src/algorithms.py
# Módulo de Algoritmos 
# Contiene implementaciones manuales de:
#   - QuickSort: Ordenamiento rápido por partición
#   - MergeSort: Ordenamiento por fusión
#   - Búsqueda Binaria: Búsqueda eficiente en listas ordenadas
#   - Búsqueda Lineal: Búsqueda secuencial simple
# Estos algoritmos se aplican directamente en los módulos de
# reportes y verificación de duplicados del sistema.
# ALGORITMO: quicksort
# Ordena una lista de diccionarios (datos de clientes/
# deudas) según una clave específica de forma eficiente.
# Complejidad Promedio: O(n log n)
# Complejidad Peor caso: O(n²) (cuando el pivote es el mínimo/máximo)
# Parámetros:
#   lista     : Lista de diccionarios o listas a ordenar
#   clave     : Nombre de la columna por la que ordenar
#   ascendente: True = menor a mayor | False = mayor a menor
# Retorno: lista ordenada
def quicksort(lista, clave, ascendente=True):
    """
    Implementación manual del algoritmo QuickSort.
    Ordena una lista de diccionarios por una clave dada.

    Ejemplo de uso:
        clientes_ordenados = quicksort(clientes, 'monto_pendiente', ascendente=False)
    """
    # Caso base: si la lista tiene 0 o 1 elementos, ya está ordenada
    if len(lista) <= 1:
        return lista

    # Elegir el pivote (usamos el elemento del medio para mejor distribución)
    indice_pivote = len(lista) // 2
    pivote = lista[indice_pivote][clave]

    # Dividir la lista en tres sublistas:
    #   menores   : elementos < pivote
    #   iguales   : elementos == pivote
    #   mayores   : elementos > pivote
    menores = [elem for elem in lista if elem[clave] < pivote]
    iguales = [elem for elem in lista if elem[clave] == pivote]
    mayores = [elem for elem in lista if elem[clave] > pivote]

    # Recursión: ordenar las sublistas menores y mayores
    # Luego concatenar en el orden correcto según dirección
    if ascendente:
        # Orden ascendente: menores + iguales + mayores
        return quicksort(menores, clave, ascendente) + iguales + quicksort(mayores, clave, ascendente)
    else:
        # Orden descendente: mayores + iguales + menores
        return quicksort(mayores, clave, ascendente) + iguales + quicksort(menores, clave, ascendente)


# ALGORITMO: mergesort
# Algoritmo de ordenamiento estable por fusión.
# Garantiza O(n log n) en todos los casos (mejor que QuickSort
# en el peor caso). Se usa para ordenar el historial de gestiones por fecha.
# Parámetros:
#   lista     : Lista de diccionarios a ordenar
#   clave     : Columna por la cual ordenar
#   ascendente: Dirección del orden
# Retorno: nueva lista ordenada (no modifica la original)
def mergesort(lista, clave, ascendente=True):
    """
    Implementación manual del algoritmo MergeSort (División y Fusión).
    Es estable: mantiene el orden relativo de elementos iguales.

    Ejemplo de uso:
        gestiones_ordenadas = mergesort(gestiones, 'fecha', ascendente=False)
    """
    # Caso base: una lista de 0 o 1 elementos ya está ordenada
    if len(lista) <= 1:
        return lista

    # Hallar el punto medio para dividir la lista
    mitad = len(lista) // 2

    # Dividir recursivamente en dos mitades
    izquierda = mergesort(lista[:mitad], clave, ascendente)
    derecha   = mergesort(lista[mitad:], clave, ascendente)

    # Fusionar las dos mitades ya ordenadas
    return _fusionar(izquierda, derecha, clave, ascendente)


def _fusionar(izquierda, derecha, clave, ascendente):
    """
    Función auxiliar privada de MergeSort.
    Fusiona dos sublistas ordenadas en una sola lista ordenada.
    """
    resultado = []  # Lista donde guardamos el resultado fusionado
    i = 0           # Índice para recorrer 'izquierda'
    j = 0           # Índice para recorrer 'derecha'

    # Comparar elemento a elemento de ambas sublistas
    while i < len(izquierda) and j < len(derecha):
        # Comparación según dirección de ordenamiento
        if ascendente:
            condicion = izquierda[i][clave] <= derecha[j][clave]
        else:
            condicion = izquierda[i][clave] >= derecha[j][clave]

        if condicion:
            resultado.append(izquierda[i])
            i += 1  # Avanzar en la sublista izquierda
        else:
            resultado.append(derecha[j])
            j += 1  # Avanzar en la sublista derecha

    # Agregar los elementos restantes de la sublista que no se agotó
    resultado.extend(izquierda[i:])
    resultado.extend(derecha[j:])

    return resultado

# ALGORITMO: busqueda_binaria_por_dni
# Buscar eficientemente un cliente por DNI/RUC en una
# lista previamente ordenada. Mucho más rápido que busqueda lineal para listas grandes.
# Complejidad: O(log n) — divide el espacio de búsqueda a la mitad en cada iteración.
# IMPORTANTE: La lista debe estar ORDENADA por DNI/RUC antes de
# llamar a esta función. Usar quicksort(lista, 'dni_ruc') primero.
#  Parámetros:
#   lista_ordenada : Lista de diccionarios ordenada por 'dni_ruc'
#   dni_buscado    : El DNI/RUC a buscar
# Retorno: índice del elemento si se encuentra, -1 si no existe

def busqueda_binaria_por_dni(lista_ordenada, dni_buscado):
    """
    Búsqueda Binaria para encontrar un cliente por DNI/RUC.
    Requiere que la lista esté ordenada por 'dni_ruc'.
    Retorna el índice del elemento encontrado o -1 si no existe.

    Ejemplo de uso:
        clientes_ord = quicksort(clientes, 'dni_ruc')
        indice = busqueda_binaria_por_dni(clientes_ord, '47856123')
        if indice != -1:
            print("¡Cliente duplicado encontrado!")
    """
    izquierda = 0                    # Límite izquierdo del espacio de búsqueda
    derecha   = len(lista_ordenada) - 1  # Límite derecho

    while izquierda <= derecha:
        # Calcular el índice del elemento central
        centro = (izquierda + derecha) // 2
        dni_centro = lista_ordenada[centro]['dni_ruc']

        if dni_centro == dni_buscado:
            return centro           # ¡Encontrado! Retornar su posición

        elif dni_centro < dni_buscado:
            # El DNI buscado está en la mitad derecha → descartar mitad izquierda
            izquierda = centro + 1

        else:
            # El DNI buscado está en la mitad izquierda → descartar mitad derecha
            derecha = centro - 1

    return -1  # No se encontró el DNI en la lista

# ALGORITMO: busqueda_lineal
# Búsqueda secuencial en una lista por cualquier campo.
# Útil para búsquedas por nombre o celular donde la lista no
# está necesariamente ordenada por ese campo.
# Complejidad: O(n) — revisa cada elemento uno por uno

# Parámetros:
#   lista  : Lista de diccionarios donde buscar
#   clave  : Campo del diccionario por el cual buscar
#   valor  : Valor que se quiere encontrar
# Retorno: lista con todos los elementos que coinciden
def busqueda_lineal(lista, clave, valor):
    """
    Búsqueda Lineal: recorre todos los elementos buscando coincidencias.
    A diferencia de la Búsqueda Binaria, no requiere que la lista
    esté ordenada. Soporta búsqueda parcial (contiene el texto).

    Ejemplo de uso:
        resultados = busqueda_lineal(clientes, 'nombres', 'Juan')
    """
    resultados = []          # Lista donde guardamos las coincidencias
    valor_lower = str(valor).lower()  # Convertir a minúsculas para búsqueda flexible

    for elemento in lista:
        # Comparación parcial (el valor buscado está contenido en el campo)
        if valor_lower in str(elemento.get(clave, '')).lower():
            resultados.append(elemento)

    return resultados

# FUNCIÓN: verificar_duplicado_dni
# Verifica si ya existe un cliente con el DNI/RUC dado.
# Aplica primero QuickSort y luego Búsqueda Binaria (más eficiente).
# Parámetros:
#   lista_clientes : Lista de diccionarios con todos los clientes
#   dni_ruc        : DNI/RUC a verificar
#   id_excluir     : ID a ignorar (para ediciones de un cliente existente)
# Retorno: (bool, dict|None) — True si es duplicado, y el cliente duplicado
def verificar_duplicado_dni(lista_clientes, dni_ruc, id_excluir=None):
    """
    Detecta si el DNI/RUC ya existe en la lista de clientes.
    Combina QuickSort + Búsqueda Binaria para mayor eficiencia académica.
    Retorna (True, datos_cliente) si es duplicado, o (False, None) si es único.
    """
    # Filtrar el cliente que estamos editando (para no compararse a sí mismo)
    lista_filtrada = [c for c in lista_clientes
                      if id_excluir is None or c['id'] != id_excluir]

    if not lista_filtrada:
        return False, None  # Lista vacía, no hay duplicados posibles

    # Paso 1: Ordenar la lista por DNI/RUC (necesario para búsqueda binaria)
    lista_ordenada = quicksort(lista_filtrada, 'dni_ruc', ascendente=True)

    # Paso 2: Aplicar búsqueda binaria para encontrar el DNI
    indice = busqueda_binaria_por_dni(lista_ordenada, str(dni_ruc))

    if indice != -1:
        # Se encontró un duplicado
        return True, lista_ordenada[indice]
    else:
        return False, None

# FUNCIÓN: ordenar_morosos_por_deuda
# Ordena la lista de clientes morosos de mayor a menor
# deuda usando QuickSort. Función específica para el reporte
# de clientes morosos.
# Parámetro: lista_morosos (list of dict)
# Retorno: lista de morosos ordenada
def ordenar_morosos_por_deuda(lista_morosos):
    """
    Ordena la lista de clientes morosos de mayor a menor deuda.
    Usa QuickSort con la clave 'total_pendiente'.
    """
    return quicksort(lista_morosos, 'total_pendiente', ascendente=False)

# FUNCIÓN: ordenar_compromisos_por_fecha
# Ordena compromisos de pago por fecha de vencimiento
# usando MergeSort (estable, ideal para fechas).
# Parámetro: lista_compromisos (list of dict)
# Retorno: lista de compromisos ordenada por fecha
def ordenar_compromisos_por_fecha(lista_compromisos):
    """
    Ordena los compromisos de pago por su fecha prometida (más próxima primero).
    Usa MergeSort para garantía de estabilidad.
    """
    return mergesort(lista_compromisos, 'fecha_prometida', ascendente=True)
