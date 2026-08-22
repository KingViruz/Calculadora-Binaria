# Calculadora de Conversiones y Arquitectura Digital

Aplicación web hecha en **Python puro** (librería estándar, sin dependencias).

## Ejecución

```bash
python3 servidor.py
```

Abre automáticamente `http://127.0.0.1:8000`.

## Estructura

| Archivo | Rol |
|---|---|
| `conversiones.py` | Núcleo algorítmico: divisiones sucesivas, teorema posicional, mapeo hexadecimal, validador de arquitectura y padding |
| `alu.py` | Fase 3: compuertas AND, OR, XOR, NAND, NOR, NOT bit a bit con tablas de verdad manuales |
| `servidor.py` | Servidor HTTP y API JSON (`/api/convertir`, `/api/alu`, `/api/configuracion`) |
| `web/` | Interfaz: `indice.html`, `estilos.css`, `aplicacion.js` (solo presentación) |

## Cumplimiento de las reglas algorítmicas

- **Prohibido lo nativo**: no se usa `int(x, base)`, `bin()`, `oct()`, `hex()` ni `format()`. Incluso `**` se sustituye por `potencia()` con multiplicaciones sucesivas.
- **Base 10 → cualquier base**: `desde_decimal()` divide entre la base, guarda los residuos en un arreglo y lo invierte.
- **Cualquier base → base 10**: `a_decimal()` recorre la cadena de derecha a izquierda sumando `dígito × base^posición`.
- **Mapeo hexadecimal**: `MAPA_SIMBOLOS` (lista, residuo → carácter) y `MAPA_VALORES` (diccionario, carácter → valor).
- **Nodo central**: `convertir()` lleva la entrada a decimal y desde ahí distribuye a las bases 2, 8, 10 y 16.
- **Overflow**: `validar_arquitectura()` compara contra `2^bits − 1`.
- **Padding**: `rellenar_izquierda()` completa 8/16/32/64 bits en binario, y el equivalente en octal (bits/3) y hexadecimal (bits/4).
- **ALU**: `operar_binarios()` recorre las dos cadenas índice por índice consultando las tablas de verdad; no usa `&`, `|` ni `^`.

## Ejemplos de prueba

| Entrada | Base | Palabra | Binario | Octal | Decimal | Hex |
|---|---|---|---|---|---|---|
| 5 | 10 | 8 bits | `00000101` | `005` | `5` | `05` |
| FF | 16 | 16 bits | `0000000011111111` | `000377` | `255` | `00FF` |
| 777 | 8 | 16 bits | `0000000111111111` | `000777` | `511` | `01FF` |
| 256 | 10 | 8 bits | Error de Overflow | | | |

ALU con 8 bits: `1010 AND 1100 = 00001000`, `OR = 00001110`, `XOR = 00000110`, `NOT A = 11110101`.
