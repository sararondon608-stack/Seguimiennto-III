# ================== LM35 + FILTROS POR CODIGO ==================
# Título del programa: lectura de temperatura con LM35 y filtros configurables

import machine   # Librería para manejar hardware del ESP32 (pines, ADC, etc.)
import time      # Librería para manejar tiempos (retardos)

# ---------------- CONFIG ----------------
ADC_PIN = 33     # Pin donde está conectado el sensor LM35
LED_PIN = 2      # Pin donde está conectado el LED

SAMPLE_FREQ_HZ = 50              # Frecuencia de muestreo (50 muestras por segundo)
SAMPLE_DELAY_MS = 1000 // SAMPLE_FREQ_HZ  # Tiempo entre muestras en milisegundos

AVG_SIZE = 10    # Tamaño de la ventana para el filtro promedio
MED_SIZE = 5     # Tamaño de la ventana para el filtro mediana
ALPHA = 0.12     # Factor del filtro IIR (suavizado)

# CODIGOS DE FILTRO
FILTRO_AVG = 1   # Código para filtro promedio
FILTRO_MED = 2   # Código para filtro mediana
FILTRO_IIR = 3   # Código para filtro IIR

# MODOS
MODO_INDEPENDIENTE = 4  # Aplicar solo un filtro
MODO_CASCADA = 5        # Aplicar todos los filtros en cadena

# Estados
filtro_seleccionado = FILTRO_AVG  # Inicialmente usa promedio
modo = MODO_INDEPENDIENTE         # Inicialmente modo independiente

# ---------------- HARDWARE ----------------
adc = machine.ADC(machine.Pin(ADC_PIN))  # Configura el pin ADC
adc.atten(machine.ADC.ATTN_11DB)         # Rango de voltaje hasta ~3.3V
adc.width(machine.ADC.WIDTH_12BIT)       # Resolución de 12 bits (0–4095)

led = machine.Pin(LED_PIN, machine.Pin.OUT)  # Configura el LED como salida

# ---------------- BUFFERS ----------------
avg_buffer = []   # Lista para almacenar valores del promedio
med_buffer = []   # Lista para almacenar valores de la mediana
iir_prev = 0.0    # Valor anterior del filtro IIR

# ---------------- FUNCIONES ----------------
def raw_to_celsius(raw):
    return raw * 3300.0 / 4095.0 / 10.0
    # Convierte valor ADC a temperatura:
    # 1. Convierte a milivoltios (0–3300 mV)
    # 2. LM35: 10 mV = 1°C

def moving_average(val):
    avg_buffer.append(val)              # Agrega nuevo valor
    if len(avg_buffer) > AVG_SIZE:      # Si supera tamaño
        avg_buffer.pop(0)               # Elimina el más antiguo
    return sum(avg_buffer) / len(avg_buffer)  # Retorna promedio

def moving_median(val):
    med_buffer.append(val)              # Agrega nuevo valor
    if len(med_buffer) > MED_SIZE:
        med_buffer.pop(0)               # Mantiene tamaño fijo
    s = sorted(med_buffer)              # Ordena valores
    return s[len(s)//2]                 # Devuelve el valor central (mediana)

def iir_filter(val):
    global iir_prev                     # Usa variable global
    iir_prev = ALPHA * val + (1-ALPHA) * iir_prev
    # Fórmula del filtro IIR (suavizado exponencial)
    return iir_prev                     # Retorna valor filtrado

# ---------------- MENU ----------------
def menu():
    print("\n===== CONTROL POR CODIGO =====")   # Título del menú
    print("f=100    -> Frecuencia")           # Cambiar frecuencia
    print("filtro=1 -> Promedio (AVG)")      # Seleccionar filtro promedio
    print("filtro=2 -> Mediana (MED)")       # Seleccionar mediana
    print("filtro=3 -> IIR")                 # Seleccionar IIR
    print("modo=4   -> Independiente")       # Un solo filtro
    print("modo=5   -> Cascada")             # Todos los filtros
    print("a=0.2    -> Alpha IIR")           # Cambiar alpha
    print("n=10     -> Ventana AVG")         # Tamaño promedio
    print("m=5      -> Ventana MED")         # Tamaño mediana
    print("==============================")

def estado():
    print("\n--- ESTADO ---")                      # Muestra configuración actual
    print("Frecuencia:", SAMPLE_FREQ_HZ, "Hz")
    print("Filtro seleccionado:", filtro_seleccionado)
    print("Modo:", modo)
    print("Alpha:", ALPHA)
    print("AVG_SIZE:", AVG_SIZE)
    print("MED_SIZE:", MED_SIZE)
    print("----------------")

# ---------------- COMANDOS ----------------
def comando(cmd):
    global SAMPLE_FREQ_HZ, SAMPLE_DELAY_MS
    global filtro_seleccionado, modo
    global ALPHA, AVG_SIZE, MED_SIZE

    try:
        if cmd.startswith("f="):   # Cambiar frecuencia
            hz = int(cmd.split("=")[1])
            if 1 <= hz <= 1000:
                SAMPLE_FREQ_HZ = hz
                SAMPLE_DELAY_MS = 1000 // hz
                print(">>> Frecuencia OK:", hz)
            else:
                print(">>> Error: frecuencia 1-1000 Hz")

        elif cmd.startswith("filtro="):   # Cambiar filtro
            val = int(cmd.split("=")[1])
            if val in (1, 2, 3):
                filtro_seleccionado = val
                print(">>> Filtro cambiado a:", val)
            else:
                print(">>> Error: use 1 (AVG), 2 (MED), 3 (IIR)")

        elif cmd.startswith("modo="):     # Cambiar modo
            val = int(cmd.split("=")[1])
            if val in (4, 5):
                modo = val
                print(">>> Modo cambiado a:", val)
            else:
                print(">>> Error: use 4 o 5")

        elif cmd.startswith("a="):        # Cambiar alpha
            val = float(cmd.split("=")[1])
            if 0 < val < 1:
                ALPHA = val
                print(">>> Alpha:", ALPHA)
            else:
                print(">>> Error: alpha entre 0 y 1")

        elif cmd.startswith("n="):        # Cambiar tamaño promedio
            val = int(cmd.split("=")[1])
            if val > 0:
                AVG_SIZE = val
                print(">>> Ventana AVG:", val)
            else:
                print(">>> Error: n > 0")

        elif cmd.startswith("m="):        # Cambiar tamaño mediana
            val = int(cmd.split("=")[1])
            if val > 0:
                MED_SIZE = val
                print(">>> Ventana MED:", val)
            else:
                print(">>> Error: m > 0")

        else:
            print(">>> Comando no reconocido")

    except:
        print(">>> Error en comando")  # Error si el formato es incorrecto

# ---------------- LOOP PRINCIPAL ----------------
while True:   # Bucle infinito

    menu()     # Muestra menú
    estado()   # Muestra estado actual
    cmd = input("Comando: ")  # Lee comando del usuario

    if cmd:
        comando(cmd)  # Ejecuta comando

    print("\n--- Adquiriendo datos (5 segundos) ---")

    for i in range(SAMPLE_FREQ_HZ * 5):  # Toma datos durante 5 segundos

        raw = adc.read()                 # Lee valor crudo del ADC
        temp = raw_to_celsius(raw)       # Convierte a temperatura

        # ---- FILTRO SELECCIONADO ----
        if filtro_seleccionado == FILTRO_AVG:
            salida = moving_average(temp)

        elif filtro_seleccionado == FILTRO_MED:
            salida = moving_median(temp)

        elif filtro_seleccionado == FILTRO_IIR:
            salida = iir_filter(temp)

        else:
            salida = temp   # Sin filtro

        # ---- MODO CASCADA ----
        if modo == MODO_CASCADA:
            salida = moving_average(salida)
            salida = moving_median(salida)
            salida = iir_filter(salida)
            # Aplica todos los filtros uno tras otro

        # ---- SALIDA ----
        print("{:.2f}".format(salida))  # Imprime con 2 decimales

        # ---- LED ----
        led.value(1)        # Enciende LED
        time.sleep_ms(5)    # Espera 5 ms
        led.value(0)        # Apaga LED

        time.sleep_ms(SAMPLE_DELAY_MS)  # Espera hasta siguiente muestra