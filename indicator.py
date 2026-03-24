import pandas as pd
from DB.connect import conect_db
from DB.query import query_gestion_day

engine, engine_local = conect_db()

def read_query():
    text_query = query_gestion_day()
    df_gestion = pd.read_sql_query(text_query, engine_local)
    engine_local.dispose()

    df_group = df_gestion.groupby(['FECHA', 'GESTOR_ID']).agg(
        gestiones = ('ACCOUNT_NUMBER', 'count'),
        productividad = ('ACCOUNT_NUMBER' , 'nunique'),
        logueo = ('AHT', 'sum'),
        aht = ('AHT', 'mean')
        ).reset_index()
    
    print(df_group)
    
read_query()