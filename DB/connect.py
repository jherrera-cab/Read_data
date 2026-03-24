import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
import pandas as pd
import xlsxwriter



def conect_db():
    load_dotenv()
    engine=None
    engine_local = None
    try:
        engine = create_engine(f"postgresql://{os.getenv('usuario_sinfin')}:{os.getenv('password_sinfin')}@{os.getenv('host_sinfin')}/{os.getenv('name_DB_sinfin')}")
        engine_local = create_engine(f"postgresql://{os.getenv('usuario_local')}:{os.getenv('password_local')}@{os.getenv('host_local')}/{os.getenv('name_DB_local')}")
       
        if engine.connect():
            print("Conexion exitosa en la base de datos Sinfin.")
                     
        if engine_local.connect():
            print("Conexion exitosa en la base de datos Local.")
        
    except Exception as e:
        print("Error en la conexion de la base de datos de datos:", e)
    

    return engine, engine_local
    
#Consulta las tablas de gestiones, crea un df nuevo e inserta filas en la tabla de la base local.    
def query_db(engine, engine_local, query_text, table_name):
    
    # Inicializar un DataFrame vacío para almacenar los resultados
    final_df = pd.DataFrame()
    
    for table, query in query_text.items():
        # Ejecutar la consulta y concatenar los resultados al DataFrame final
        df = pd.read_sql_query(query, engine)
        final_df = pd.concat([final_df, df], ignore_index=True)
        
    final_df.to_sql(table_name, engine_local, if_exists='append', index=False, schema='data_sinfin')    
    
    # Exportar el DataFrame final a un archivo CSV
    path_csv_local = r'C:\Users\jherrera\Desktop\gestion_data.csv'
    final_df.to_csv(path_csv_local, index=False)
    df_group = final_df.groupby(['ENTIDAD_ID']).agg(
        Q = ('ENTIDAD_ID', 'count')
    ).reset_index()
    df_group=df_group.sort_values('ENTIDAD_ID')
    print('\n/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*\n')
    print(f'Se realizo el insert de: {len(final_df)} filas, en la tabla {table_name}\n')
    
    print(df_group)
    
    
def query_transform(querys, session, text):
    
    try:
        for query in querys:
            session.execute(query)
        
        session.commit()
        print(f'Finalización ejecución bloque: {text}')
    except Exception as e:
        print(f'No se pudieron ejecutar las transformaciones: {text}', e)
    finally:
        session.close()
   
    
def query_obligations(query_sinfin, query_local, engine, engine_local, text):
    
    query_obligations_sinfin = {}
    
    for table, sql in query_sinfin.items():
        query_obligations_sinfin[table]    = pd.read_sql(sql, engine)
        
    
    df_obligations_sinfin = pd.concat(query_obligations_sinfin)
    
    df_obligations_local= pd.read_sql(query_local, engine_local)
    
    df_obligations_sinfin['key'] = df_obligations_sinfin['ENTIDAD_ID'] + df_obligations_sinfin['ACCOUNT_NUMBER'] + df_obligations_sinfin['IDENTIFICACION']
    df_obligations_local['key'] = df_obligations_local['ENTIDAD_ID'] + df_obligations_local['ACCOUNT_NUMBER'] + df_obligations_local['IDENTIFICACION']

    df_obligations_sinfin = df_obligations_sinfin.drop_duplicates(subset=['key'])

    df_obligations_sinfin = df_obligations_sinfin.drop('key', axis=1)
    
    print(f'Tamaño base local: {len(df_obligations_local)}\n')
    print(f'Tamaño base sinfin: {len(df_obligations_sinfin)}\n')
    
    df_obligations_sinfin.to_sql('obligaciones', engine_local, if_exists='append', index=False, schema='data_sinfin')    
    
    
    print(f"Se ha finalizado la actualización de las obligaciones.")
    
    #return new_rows
    
def query_update(engine, text_query):
    df = pd.read_sql_query(text_query, engine)
    return df 