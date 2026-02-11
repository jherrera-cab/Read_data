from DB.connect import conect_db, query_db, query_transform, query_obligations, query_update
from up_date_nomina import update_data_nomina
from DB.query import *
from sqlalchemy.orm import sessionmaker
import time
from datetime import datetime, timedelta
from psycopg2.extras import execute_batch
from functools import wraps
import psycopg2
import pandas as pd
import re

table_name_gestion  = 'gestion'
table_name_promises = 'promesas'
table_name_payments = 'pagos'


def definition_date():
    to_day = datetime.now().weekday()
    type_date=int(input('Desea actualizar una fecha espesifica?\n1- para si:\n2- para no:\n'))
    if type_date==1:
        date_read=input('Ingrese la fecha a consultar:\n')
    else:
        if to_day == 0:
            date_read = datetime.now() - timedelta(days=2)
            date_read = date_read.strftime('%Y/%m/%d')
        else:
            date_read = datetime.now() - timedelta(days=1)
            date_read = date_read.strftime('%Y/%m/%d')

    print(f'Se realizará la actualización para el dia {date_read}')
    return(date_read)


engine, engine_local = conect_db()
"""date_query = definition_date()"""
Session = sessionmaker(bind=engine_local)
session = Session()

def time_execut(func):
    @wraps(func)
    def wrapper (*arg, **kargs):
        start = time.perf_counter()
        result = func(*arg, **kargs)
        end = time.perf_counter()
        elapsed_time = (end - start) / 60 if (end - start) > 60 else end - start 
        unit = 'minutos' if (end - start) > 60 else 'segundos'
        print(f'\nTiempo de ejecución {elapsed_time:.2f} {unit}\n')
        
        return result
    return wrapper

@time_execut
def update_entidad(df, entidad):
    con = psycopg2.connect("dbname=Estrategia user=CDM password=password host=localhost port=5432")
    cur = con.cursor()
    data = df[[
        'ENTIDAD_ID',
        'ACCOUNT_NUMBER'
        
    ]].values.tolist()
    # Ejecutar las actualizaciones en bloque
    execute_batch(cur, """
        UPDATE data_sinfin.{}
        SET "ENTIDAD_ID" = %s
        WHERE "ACCOUNT_NUMBER" = %s
    """.format(entidad), data)
    print('Se finalizo la actualización de la base de datos')
    con.commit()
    cur.close()
    con.close()

@time_execut
def read_db_entidad():
    print(f'Inicio ejecución bloque: Correccion entidad_id')
    list_update = {'BOOKING': {'table': 'gestion',
                               'entidad_false': 'Booking',
                               'entidad_true' : 'BOOKING'},
                   'INCOMERCIO' : {'table': 'gestion',
                                   'entidad_false': 'Incomercio',
                                   'entidad_true' : 'INCOMERCIO'}}
    i=0
    for key, value in list_update.items():
        
        text_query = read_obligations_entidad(value['table'], value['entidad_false'])
        df = query_update(engine_local, text_query)
        df['ENTIDAD_ID'] = value['entidad_true']
        if len(df)>0:
            update_entidad(df, value['table'])
        else:
            i =+ 1
    if i == 2:
        print(f'No se hace la actualización de datos en Entidad_id')
    
#Lectura de gestiones*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*
@time_execut
def Gestion(date_query):
    gestion_query_text = gestion_db_external(date_query)
    query_db(engine, engine_local, gestion_query_text, table_name_gestion)
    
#Modeling Obligaciones*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*
@time_execut
def Obligaciones(date_query):
    query_sinfin, query_local = read_obligations(date_query)
    query_obligations(query_sinfin, query_local, engine, engine_local, 'Obligaciones')
    
#Lectura de promesas*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*
@time_execut
def Promesa(date_query):
    promises_query_text = promises_db_external(date_query)
    query_db(engine, engine_local, promises_query_text, table_name_promises)
    
@time_execut        
def Pagos(date_query):
    payment_query_text = modeling_payments(date_query)
    query_db(engine, engine_local, payment_query_text, table_name_payments)
    
#Movimiento de efectos */*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*
@time_execut
def Movimiento(date_query):
    query_transform(transform_data(), session, "Movimiento de efectos" )

#Actualización mejor y ultimo efecto*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*
@time_execut
def Mejor_efecto(date_query):
    query_transform(update_top_efect(), session, "Actualización mejor efecto")

@time_execut        
def Ultimo_efecto(date_query):
    query_transform(update_ultimate_efect(), session, "Actualización ultimo efecto")
    
#Modeling state liquidación*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*/*
@time_execut 
def Liquidacion(date_query):
    query_transform(transform_liquidation(), session, "Actualización estado promesas y liquidación")
    
    
  
blocks={
    'Gestion'       :   1,
    'Promesa'       :   1,
    'Pagos'         :   1,
    'Movimiento'    :   0,
    'Mejor_efecto'  :   0,
    'Ultimo_efecto' :   0,
    'Liquidacion'   :   0,
    'Obligaciones'  :   0
}

"""for block, value in blocks.items():
    if value == 1:
        print(f'\nInicio ejecución bloque: {block}\n')
        func=globals()[block]
        func()
 
read_db_entidad()"""

def generate_df_followup_cases():

    txt_query_followUp_cases = followUp_cases()
    df_followup_cases = pd.read_sql_query(txt_query_followUp_cases, engine_local)
    
    df_followup_cases_cali = df_followup_cases[df_followup_cases['sucursal'] == 'CALI']
    df_followup_cases_cali = df_followup_cases_cali.drop_duplicates(subset='ACCOUNT_NUMBER')
    
    df_followup_cases_bogota = df_followup_cases[df_followup_cases['sucursal'] == 'BOGOTA']
    df_followup_cases_cali = df_followup_cases_cali.drop_duplicates(subset='ACCOUNT_NUMBER')

    df_followup_cases_cali.to_excel(fr'Z:\3 Equipo Cali\1. Agentes\SEGUIMIENTOS\seguimiento_diario.xlsx', index=False)
    df_followup_cases_bogota.to_excel(fr'Z:\2. Equipo Bogotá\1. Agentes\SEGUIMIENTOS\seguimiento_diario.xlsx', index=False)
    
    print('Se han creado los archivos de seguimiento por oficina')

def control_pay():
    consolidated_pay = pd.read_excel(r'C:\Users\jherrera\Downloads\Pagos actualizados   Ult. act.  27 11.xlsx')
    consolidated_pay['CTA CONTR'] = consolidated_pay['CTA CONTR'].astype(str)
    consolidated_pay_bd = pd.read_sql_query(query_pay_db(), engine_local)
    
    df_pay_merge = pd.merge(consolidated_pay, consolidated_pay_bd, left_on='CTA CONTR', right_on='ACCOUNT_NUMBER', how='left', indicator=True)
    df_pay_merge.to_excel('pagos.xlsx', index=False)

   
def definition_date_update():
    last_date_df = pd.read_sql_query(definitin_date_read(), engine_local) 
    print(f'consulta ultimo dia: {last_date_df}')
    
    last_date = pd.to_datetime(last_date_df['HISTORY_DATE'].iloc[0])
    last_date
    diferences_day = ((last_date + timedelta(days=1)) - (datetime.now() - timedelta(days=1))).days
    day_init = datetime.now() - timedelta(days=abs(diferences_day))
    day_end = datetime.now() - timedelta(days=1)
    
    #day_init = datetime.strptime('2025/01/01', '%Y/%m/%d')  # Convertir a datetime
    #day_end = datetime.strptime('2025/03/25', '%Y/%m/%d') 
    
    current_day = day_init 
    
    while current_day <= day_end:
        
        print(f'\nActualización de datos para el día: {current_day}\n')
        if current_day.weekday() != 6:
            date_query = current_day.strftime('%Y/%m/%d')
            print(f'Consulta del día: {date_query}')
            for block, value in blocks.items():
                if value == 1:
                    print(f'\nInicio ejecución bloque: {block}\n')
                    func=globals()[block]
                    func(date_query)
        
        current_day += timedelta(days=1)
    

#update_data_nomina(engine_local)  
#control_pay()  
#generate_df_followup_cases()    
definition_date_update()    
#read_db_entidad()

engine.dispose()
engine_local.dispose()



