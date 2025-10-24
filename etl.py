import pandas as pd
from datetime import datetime
import mysql.connector

try:
    conexion = mysql.connector.connect(
        host="localhost",
        user="root",
        password="hola",
        database="BusesRedAnalisis"
    )
    cursor = conexion.cursor()
    print("Conexión a la base de datos exitosa.")
except mysql.connector.Error as err:
    print(f"Error de conexión a MySQL: {err}")
    exit()

try:
    df = pd.read_csv('buses_red_complejo.csv')
    print(f"Archivo 'buses_red_complejo.csv' cargado con {len(df)} registros.")
except FileNotFoundError:
    print("Error: El archivo 'buses_red_complejo.csv' no se encuentra.")
    cursor.close()
    conexion.close()
    exit()

dim_tiempo_keys = {}
dim_usuario_keys = {}
dim_pago_keys = {}
dim_ruta_keys = {}
dim_linea_keys = set()
dim_bus_keys = set()

id_tiempo_counter = 0
id_usuario_counter = 0
id_pago_counter = 0
id_ruta_counter = 0

dias_semana_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

for index, row in df.iterrows():
    fecha_dt = datetime.strptime(row['fecha'], '%Y-%m-%d')
    fecha_str = row['fecha']
    
    if fecha_str not in dim_tiempo_keys:
        id_tiempo_counter += 1
        dim_tiempo_keys[fecha_str] = id_tiempo_counter
        dia_semana_str = dias_semana_es[fecha_dt.weekday()]
        sql_tiempo = "INSERT INTO Dim_Tiempo (id_tiempo, fecha, anio, mes, dia_semana) VALUES (%s, %s, %s, %s, %s)"
        valores_tiempo = (id_tiempo_counter, fecha_str, fecha_dt.year, fecha_dt.month, dia_semana_str)
        try:
            cursor.execute(sql_tiempo, valores_tiempo)
        except mysql.connector.Error as e:
            if e.errno != 1062:
                print(f"Error al insertar en Dim_Tiempo: {e}")
    id_tiempo = dim_tiempo_keys[fecha_str]

    id_linea = int(row['id_linea'])
    if id_linea not in dim_linea_keys:
        dim_linea_keys.add(id_linea)
        sql_linea = "INSERT INTO Dim_Linea (id_linea, nombre_linea) VALUES (%s, %s)"
        valores_linea = (id_linea, f"Línea {id_linea}")
        try:
            cursor.execute(sql_linea, valores_linea)
        except mysql.connector.Error as e:
            if e.errno != 1062:
                print(f"Error al insertar en Dim_Linea: {e}")

    id_bus = int(row['id_bus'])
    if id_bus not in dim_bus_keys:
        dim_bus_keys.add(id_bus)
        sql_bus = "INSERT INTO Dim_Bus (id_bus) VALUES (%s)"
        valores_bus = (id_bus,)
        try:
            cursor.execute(sql_bus, valores_bus)
        except mysql.connector.Error as e:
            if e.errno != 1062:
                print(f"Error al insertar en Dim_Bus: {e}")

    tipo_usuario = row['tipo_usuario']
    if tipo_usuario not in dim_usuario_keys:
        id_usuario_counter += 1
        dim_usuario_keys[tipo_usuario] = id_usuario_counter
        sql_usuario = "INSERT INTO Dim_Usuario (tipo_usuario) VALUES (%s)"
        valores_usuario = (tipo_usuario,)
        try:
            cursor.execute(sql_usuario, valores_usuario)
            dim_usuario_keys[tipo_usuario] = cursor.lastrowid
        except mysql.connector.Error as e:
            if e.errno == 1062:
                cursor.execute("SELECT id_tipo_usuario FROM Dim_Usuario WHERE tipo_usuario = %s", (tipo_usuario,))
                dim_usuario_keys[tipo_usuario] = cursor.fetchone()[0]
            else:
                print(f"Error al insertar en Dim_Usuario: {e}")
    id_tipo_usuario = dim_usuario_keys[tipo_usuario]

    tipo_pago = row['tipo_pago']
    if tipo_pago not in dim_pago_keys:
        id_pago_counter += 1
        dim_pago_keys[tipo_pago] = id_pago_counter
        sql_pago = "INSERT INTO Dim_Pago (tipo_pago) VALUES (%s)"
        valores_pago = (tipo_pago,)
        try:
            cursor.execute(sql_pago, valores_pago)
            dim_pago_keys[tipo_pago] = cursor.lastrowid
        except mysql.connector.Error as e:
            if e.errno == 1062:
                cursor.execute("SELECT id_tipo_pago FROM Dim_Pago WHERE tipo_pago = %s", (tipo_pago,))
                dim_pago_keys[tipo_pago] = cursor.fetchone()[0]
            else:
                print(f"Error al insertar en Dim_Pago: {e}")
    id_tipo_pago = dim_pago_keys[tipo_pago]

    comuna_origen = row['comuna_origen']
    comuna_destino = row['comuna_destino']
    ruta_key = (comuna_origen, comuna_destino)
    
    if ruta_key not in dim_ruta_keys:
        id_ruta_counter += 1
        dim_ruta_keys[ruta_key] = id_ruta_counter
        sql_ruta = "INSERT INTO Dim_Ruta (comuna_origen, comuna_destino) VALUES (%s, %s)"
        valores_ruta = (comuna_origen, comuna_destino)
        try:
            cursor.execute(sql_ruta, valores_ruta)
            dim_ruta_keys[ruta_key] = cursor.lastrowid
        except mysql.connector.Error as e:
            if e.errno == 1062:
                cursor.execute("SELECT id_ruta FROM Dim_Ruta WHERE comuna_origen = %s AND comuna_destino = %s", ruta_key)
                dim_ruta_keys[ruta_key] = cursor.fetchone()[0]
            else:
                print(f"Error al insertar en Dim_Ruta: {e}")
    id_ruta = dim_ruta_keys[ruta_key]

    id_viaje = int(row['id_viaje'])
    sql_viaje = """
    INSERT INTO Fact_Viaje (
        id_viaje, id_tiempo, id_linea, id_tipo_usuario, id_tipo_pago, id_bus, id_ruta, 
        valor_pago, tiempo_viaje_min, retraso_salida_min, ocupacion_promedio
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    valores_viaje = (
        id_viaje, 
        id_tiempo, 
        id_linea, 
        id_tipo_usuario, 
        id_tipo_pago, 
        id_bus, 
        id_ruta,
        row['valor_pago'], 
        row['tiempo_viaje_min'], 
        row['retraso_salida_min'], 
        row['ocupacion_promedio']
    )
    
    try:
        cursor.execute(sql_viaje, valores_viaje)
    except mysql.connector.Error as e:
        if e.errno != 1062:
            print(f"Error al insertar en Fact_Viaje (ID {id_viaje}): {e}")

conexion.commit()
cursor.close()
conexion.close()
