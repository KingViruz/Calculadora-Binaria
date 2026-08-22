"""
FASE 3 - Capa de Aritmética Lógica (ALU).

Simula las compuertas de una Unidad Aritmético Lógica recorriendo dos cadenas
binarias bit a bit y aplicando las tablas de verdad escritas a mano.
"""

from conversiones import (ErrorConversion, TAMANOS_PALABRA, NOMBRES_PALABRA,
                          a_decimal, desde_decimal, limpiar_entrada,
                          rellenar_izquierda, validar_cadena)

# --------------------------------------------------------------------------
# TABLAS DE VERDAD (escritas manualmente, sin operadores &, | ni ^)
# --------------------------------------------------------------------------
TABLA_AND = {('0', '0'): '0', ('0', '1'): '0', ('1', '0'): '0', ('1', '1'): '1'}
TABLA_OR = {('0', '0'): '0', ('0', '1'): '1', ('1', '0'): '1', ('1', '1'): '1'}
TABLA_XOR = {('0', '0'): '0', ('0', '1'): '1', ('1', '0'): '1', ('1', '1'): '0'}
TABLA_NAND = {('0', '0'): '1', ('0', '1'): '1', ('1', '0'): '1', ('1', '1'): '0'}
TABLA_NOR = {('0', '0'): '1', ('0', '1'): '0', ('1', '0'): '0', ('1', '1'): '0'}
TABLA_NOT = {'0': '1', '1': '0'}

COMPUERTAS = {
    'AND': TABLA_AND,
    'OR': TABLA_OR,
    'XOR': TABLA_XOR,
    'NAND': TABLA_NAND,
    'NOR': TABLA_NOR,
}

COMPUERTAS_UNARIAS = ['NOT']


def preparar_operando(texto, bits, etiqueta):
    """Limpia, valida y rellena un operando binario al ancho del registro."""
    cadena = limpiar_entrada(texto)
    if cadena == '':
        raise ErrorConversion('El operando %s está vacío.' % etiqueta, 'Entrada vacía')

    validar_cadena(cadena, 2)

    if len(cadena) > bits:
        raise ErrorConversion(
            'Overflow / Desbordamiento de Registro: el operando %s tiene %d bits '
            'y no cabe en la arquitectura de %d bits (%s).'
            % (etiqueta, len(cadena), bits, NOMBRES_PALABRA[bits]),
            'Overflow')

    return rellenar_izquierda(cadena, bits)


def aplicar_compuerta(bit_a, bit_b, compuerta):
    """Consulta la tabla de verdad de la compuerta para un par de bits."""
    if compuerta not in COMPUERTAS:
        raise ErrorConversion('Compuerta no soportada: %s' % compuerta)
    return COMPUERTAS[compuerta][(bit_a, bit_b)]


def operar_binarios(cadena_a, cadena_b, compuerta):
    """Recorre ambas cadenas índice por índice y construye el flujo resultante."""
    resultado = ''
    indice = 0
    while indice < len(cadena_a):
        resultado = resultado + aplicar_compuerta(
            cadena_a[indice], cadena_b[indice], compuerta)
        indice = indice + 1
    return resultado


def negar_binario(cadena):
    """Complemento a 1: invierte cada bit dentro del ancho del registro."""
    resultado = ''
    indice = 0
    while indice < len(cadena):
        resultado = resultado + TABLA_NOT[cadena[indice]]
        indice = indice + 1
    return resultado


def desplazar(cadena, direccion, cantidad):
    """Desplazamiento lógico dentro del registro (los bits que salen se pierden)."""
    bits = len(cadena)
    if cantidad >= bits:
        return rellenar_izquierda('', bits)

    if direccion == 'IZQUIERDA':
        desplazada = cadena[cantidad:]
        relleno = 0
        while relleno < cantidad:
            desplazada = desplazada + '0'
            relleno = relleno + 1
        return desplazada

    desplazada = cadena[:bits - cantidad]
    return rellenar_izquierda(desplazada, bits)


def tabla_de_verdad(compuerta):
    """Devuelve la tabla de verdad de la compuerta para mostrarla en pantalla."""
    if compuerta in COMPUERTAS_UNARIAS:
        return [{'a': entrada, 'b': None, 'salida': salida}
                for entrada, salida in TABLA_NOT.items()]
    tabla = COMPUERTAS[compuerta]
    return [{'a': par[0], 'b': par[1], 'salida': salida}
            for par, salida in tabla.items()]


def ejecutar(operando_a, operando_b, compuerta, bits):
    """Punto de entrada de la ALU: valida, opera y describe el resultado."""
    if bits not in TAMANOS_PALABRA:
        raise ErrorConversion('Tamaño de palabra no soportado: %s' % bits)

    compuerta = compuerta.upper()
    cadena_a = preparar_operando(operando_a, bits, 'A')

    if compuerta in COMPUERTAS_UNARIAS:
        cadena_b = None
        resultado = negar_binario(cadena_a)
    else:
        cadena_b = preparar_operando(operando_b, bits, 'B')
        resultado = operar_binarios(cadena_a, cadena_b, compuerta)

    decimal_resultado = a_decimal(resultado, 2)
    return {
        'compuerta': compuerta,
        'bits': bits,
        'nombre_palabra': NOMBRES_PALABRA[bits],
        'operando_a': cadena_a,
        'operando_b': cadena_b,
        'resultado': resultado,
        'decimal_a': a_decimal(cadena_a, 2),
        'decimal_b': a_decimal(cadena_b, 2) if cadena_b is not None else None,
        'decimal_resultado': decimal_resultado,
        'octal_resultado': desde_decimal(decimal_resultado, 8),
        'hex_resultado': desde_decimal(decimal_resultado, 16),
        'tabla': tabla_de_verdad(compuerta),
    }
