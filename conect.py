import psycopg2
import csv
from DB.query import query_db_external
import pandas as pd
from dotenv import load_dotenv
import os
from sqlalchemy import create_engine

load_dotenv()   

try:
    
    host_external = os.getenv('host_sinfin')
    database_external = os.getenv('name_DB_sinfin')
    user_external = os.getenv('usuario_sinfin')
    password_external = os.getenv('password_sinfin')
    
    # Establecer la conexión al servidor externo
    conn_external = psycopg2.connect(
        host="172.18.172.167",
        database="datamining",
        user="offshoring",
        password="password"
    )

    # Comprobar si la conexión está abierta
    if conn_external:
        print("Conexión establecida correctamente a la base de datos externa.")


    date_query = "2024-04-29"
    # Ejecutar la consulta SQL en la base de datos externa
    query_text = query_db_external(date_query)
    path_local = r'C:\Users\jherrera\Desktop'
    
    # Crear un cursor para ejecutar consultas
    cursor_external = conn_external.cursor()
    df_query_gestion = pd.DataFrame()
    
    for table, query in query_text.items():
        
        df =pd.read_sql_query(query, conn_external)
        df_query_gestion = pd.concat([df_query_gestion, df], ignore_index=True)
        df_query_gestion.to_csv(path_local + '\Query_gestion.csv', index=False)
    # Cerrar el cursor y la conexión
    cursor_external.close()
    conn_external.close()

except psycopg2.Error as e:
    print("Error al conectar a la base de datos externa:", e)


try:
    host_local = os.getenv('host_local')
    database_local = os.getenv('name_DB_local')
    user_local = os.getenv('usuario_local')
    password_local = os.getenv('password_local')    
    
    # Establecer la conexión a la base de datos local
    conn_local = psycopg2.connect(
    host_local,
    database_local,
    user_local,
    password_local,
    )
    
    
    # Crear un cursor para ejecutar consultas en la base de datos local
    cursor_local = conn_local.cursor()
    
except psycopg2.Error as e:
    print("Error al conectar a la base de datos externa:", e)
    
    
def conect_db():
    load_dotenv()
    engine_local = None
    try:
        engine_local = create_engine(f"postgresql://{os.getenv('usuario_local')}:{os.getenv('password_local')}@{os.getenv('host_local')}/{os.getenv('name_DB_local')}")
                     
        if engine_local.connect():
            print("Conexion exitosa en la base Local.")
        
    except Exception as e:
        print("Error en la conexion de la base de datos de datos:", e)
    

    return engine_local 