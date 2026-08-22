"""
Núcleo de conversión entre sistemas numéricos.

REGLA DEL PROYECTO: prohibido usar int(cadena, base), bin(), oct(), hex()
o format(). Todo se resuelve con aritmética manual:
  - Cualquier base -> Decimal : teorema fundamental de la numeración.
  - Decimal -> Cualquier base : método de divisiones sucesivas.
  - Hexadecimal               : mapeo manual de símbolos (10..15 -> A..F).
"""

# --------------------------------------------------------------------------
# MAPEO MANUAL DE SÍMBOLOS  (residuo -> carácter  y  carácter -> valor)
# --------------------------------------------------------------------------
MAPA_SIMBOLOS = ['0', '1', '2', '3', '4', '5', '6', '7',
                 '8', '9', 'A', 'B', 'C', 'D', 'E', 'F']

MAPA_VALORES = {
    '0': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
    '8': 8, '9': 9, 'A': 10, 'B': 11, 'C': 12, 'D': 13, 'E': 14, 'F': 15,
}

BASES_VALIDAS = [2, 8, 10, 16]
TAMANOS_PALABRA = [8, 16, 32, 64]

NOMBRES_BASE = {2: 'Binario', 8: 'Octal', 10: 'Decimal', 16: 'Hexadecimal'}
NOMBRES_PALABRA = {8: 'Byte', 16: 'Word', 32: 'DWord', 64: 'QWord'}

# Cuántos bits representa un dígito de cada base (para el relleno / padding).
BITS_POR_DIGITO = {2: 1, 8: 3, 16: 4}


class ErrorConversion(Exception):
    """Error controlado que la interfaz muestra al usuario."""

    def __init__(self, mensaje, tipo='Error'):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.tipo = tipo


# --------------------------------------------------------------------------
# UTILIDADES ARITMÉTICAS MANUALES
# --------------------------------------------------------------------------
def potencia(base, exponente):
    """base ** exponente calculado con multiplicaciones sucesivas."""
    resultado = 1
    contador = 0
    while contador < exponente:
        resultado = resultado * base
        contador = contador + 1
    return resultado


def simbolo_del_valor(valor):
    """Traduce un residuo numérico (0..15) a su símbolo ('0'..'9','A'..'F')."""
    if valor < 0 or valor > 15:
        raise ErrorConversion('Residuo fuera del rango de símbolos: %d' % valor)
    return MAPA_SIMBOLOS[valor]


def valor_del_simbolo(simbolo):
    """Traduce un símbolo ('0'..'9','A'..'F') a su valor numérico."""
    if simbolo not in MAPA_VALORES:
        raise ErrorConversion(
            "El símbolo '%s' no pertenece a ningún sistema soportado." % simbolo,
            'Símbolo inválido')
    return MAPA_VALORES[simbolo]


def rellenar_izquierda(cadena, ancho, caracter='0'):
    """Algoritmo de padding: completa la cadena hasta ocupar el registro."""
    resultado = cadena
    while len(resultado) < ancho:
        resultado = caracter + resultado
    return resultado


# --------------------------------------------------------------------------
# FASE 1 - VALIDADOR DE ARQUITECTURA
# --------------------------------------------------------------------------
def limpiar_entrada(texto):
    """Normaliza el texto: mayúsculas, sin espacios, sin prefijos ni separadores."""
    limpio = ''
    for caracter in texto.strip().upper():
        if caracter == ' ' or caracter == '_' or caracter == '.':
            continue
        limpio = limpio + caracter

    # Prefijos habituales de notación (0B1010, 0X1F, 0O17).
    if len(limpio) > 2 and limpio[0] == '0' and limpio[1] in ('B', 'X', 'O'):
        limpio = limpio[2:]

    return limpio


def detectar_bases_posibles(cadena):
    """Detecta en qué sistemas numéricos podría estar escrito el dato."""
    posibles = []
    for base in BASES_VALIDAS:
        if cadena != '' and es_valida_en_base(cadena, base):
            posibles.append(base)
    return posibles


def es_valida_en_base(cadena, base):
    """True si todos los dígitos de la cadena pertenecen a la base indicada."""
    for simbolo in cadena:
        if simbolo not in MAPA_VALORES:
            return False
        if MAPA_VALORES[simbolo] >= base:
            return False
    return True


def validar_cadena(cadena, base):
    """Valida símbolo por símbolo que el número pertenezca a la base declarada."""
    if cadena == '':
        raise ErrorConversion('Debe ingresar un número.', 'Entrada vacía')

    if cadena[0] == '-':
        raise ErrorConversion(
            'Esta ALU trabaja con registros sin signo (unsigned). '
            'No se admiten valores negativos.', 'Valor no soportado')

    for posicion in range(len(cadena)):
        simbolo = cadena[posicion]
        if simbolo not in MAPA_VALORES or MAPA_VALORES[simbolo] >= base:
            raise ErrorConversion(
                "El dígito '%s' (posición %d) no existe en base %d (%s)."
                % (simbolo, posicion + 1, base, NOMBRES_BASE[base]),
                'Dígito inválido')


def valor_maximo(bits):
    """Capacidad máxima del registro: 2^bits - 1."""
    return potencia(2, bits) - 1


def bits_ocupados(valor_decimal):
    """Cantidad mínima de bits necesarios para almacenar el valor."""
    if valor_decimal == 0:
        return 1
    contador = 0
    resto = valor_decimal
    while resto > 0:
        resto = resto // 2
        contador = contador + 1
    return contador


def validar_arquitectura(valor_decimal, bits):
    """Verifica que el dato quepa en el tamaño de palabra elegido."""
    maximo = valor_maximo(bits)
    if valor_decimal > maximo:
        raise ErrorConversion(
            'Overflow / Desbordamiento de Registro: el valor %d necesita %d bits, '
            'pero la arquitectura de %d bits (%s) solo admite hasta %d.'
            % (valor_decimal, bits_ocupados(valor_decimal), bits,
               NOMBRES_PALABRA[bits], maximo),
            'Overflow')


def digitos_por_registro(bits, base):
    """Ancho fijo del registro expresado en dígitos de la base indicada."""
    bits_digito = BITS_POR_DIGITO[base]
    cantidad = bits // bits_digito
    if bits % bits_digito != 0:
        cantidad = cantidad + 1
    return cantidad


# --------------------------------------------------------------------------
# FASE 2 - MOTOR DE CONVERSIÓN CRUZADA (enfoque de Nodo Central)
# --------------------------------------------------------------------------
def a_decimal(cadena, base):
    """
    Cualquier base -> Base 10 mediante el teorema fundamental de la numeración:
        valor = SUM( digito_i * base^posicion_i )
    donde la posición 0 es el dígito menos significativo (el de la derecha).
    """
    validar_cadena(cadena, base)

    total = 0
    longitud = len(cadena)
    posicion = 0
    while posicion < longitud:
        simbolo = cadena[longitud - 1 - posicion]      # se recorre de derecha a izquierda
        digito = valor_del_simbolo(simbolo)
        total = total + digito * potencia(base, posicion)
        posicion = posicion + 1

    return total


def desde_decimal(valor_decimal, base):
    """
    Base 10 -> Cualquier base mediante divisiones sucesivas:
    se divide entre la base guardando los residuos y al final se invierten.
    """
    if valor_decimal == 0:
        return '0'

    residuos = []
    cociente = valor_decimal
    while cociente > 0:
        residuo = cociente % base
        residuos.append(simbolo_del_valor(residuo))    # mapeo manual 10..15 -> A..F
        cociente = cociente // base

    # Reversión del arreglo de residuos para construir el resultado.
    resultado = ''
    indice = len(residuos) - 1
    while indice >= 0:
        resultado = resultado + residuos[indice]
        indice = indice - 1

    return resultado


def detalle_divisiones(valor_decimal, base):
    """Traza paso a paso de las divisiones sucesivas (para mostrar el proceso)."""
    pasos = []
    if valor_decimal == 0:
        return [{'dividendo': 0, 'cociente': 0, 'residuo': 0, 'simbolo': '0'}]

    cociente = valor_decimal
    while cociente > 0:
        residuo = cociente % base
        pasos.append({
            'dividendo': cociente,
            'cociente': cociente // base,
            'residuo': residuo,
            'simbolo': simbolo_del_valor(residuo),
        })
        cociente = cociente // base
    return pasos


def detalle_posicional(cadena, base):
    """Traza del teorema fundamental: dígito x base^posición."""
    pasos = []
    longitud = len(cadena)
    posicion = 0
    while posicion < longitud:
        simbolo = cadena[longitud - 1 - posicion]
        digito = valor_del_simbolo(simbolo)
        peso = potencia(base, posicion)
        pasos.append({
            'simbolo': simbolo,
            'digito': digito,
            'posicion': posicion,
            'peso': peso,
            'aporte': digito * peso,
        })
        posicion = posicion + 1
    pasos.reverse()
    return pasos


def convertir(texto, base_origen, bits):
    """
    NODO CENTRAL: recibe el dato en cualquier base, lo lleva a decimal y desde
    ahí lo distribuye a las bases 2, 8, 10 y 16 con relleno de registro.
    """
    if base_origen not in BASES_VALIDAS:
        raise ErrorConversion('Base de origen no soportada: %s' % base_origen)
    if bits not in TAMANOS_PALABRA:
        raise ErrorConversion('Tamaño de palabra no soportado: %s' % bits)

    cadena = limpiar_entrada(texto)
    validar_cadena(cadena, base_origen)

    valor_decimal = a_decimal(cadena, base_origen)     # 1) puente a base 10
    validar_arquitectura(valor_decimal, bits)          # 2) validación de arquitectura

    registros = {}
    for base in [2, 8, 16]:                            # 3) distribución a las demás bases
        crudo = desde_decimal(valor_decimal, base)
        registros[base] = rellenar_izquierda(crudo, digitos_por_registro(bits, base))
    registros[10] = desde_decimal(valor_decimal, 10)

    usados = bits_ocupados(valor_decimal)
    return {
        'entrada': cadena,
        'base_origen': base_origen,
        'nombre_base_origen': NOMBRES_BASE[base_origen],
        'bits': bits,
        'nombre_palabra': NOMBRES_PALABRA[bits],
        'binario': registros[2],
        'octal': registros[8],
        'decimal': registros[10],
        'hexadecimal': registros[16],
        'valor_decimal': valor_decimal,
        'valor_maximo': valor_maximo(bits),
        'bits_usados': usados,
        'bits_libres': bits - usados,
        'ocupacion': (usados * 100) // bits,
        'bases_detectadas': [NOMBRES_BASE[b] for b in detectar_bases_posibles(cadena)],
        'pasos_posicional': detalle_posicional(cadena, base_origen),
        'pasos_division': detalle_divisiones(valor_decimal, 2),
    }
