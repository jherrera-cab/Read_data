from DB.connect import conect_db
from DB.query import read_gestion_grover, read_obligations_grover
import pandas as pd
import numpy as np
import os
from datetime import timedelta

engine, engine_local = conect_db()
date_init = input('Ingrese la fecha inicio: ')

def definition_date_end(date_init):
    date_init = pd.to_datetime(date_init)
    if date_init.day_name() == 'Monday':
        date_end = timedelta(days=5) + date_init
        print(f'Periodo de lectura para el reporte:\n{date_init.strftime('%d/%m/%Y')}\n{date_end.strftime('%d/%m/%Y')}')
        
        return date_end
    
date_end = definition_date_end(date_init)
    
text_query_gestion = read_gestion_grover(date_init, date_end)
text_query_obligations = read_obligations_grover()

df_gestion = pd.read_sql_query(text_query_gestion, engine_local)

def read_file_etiquetas():
    path = r'Z:\2. Carteras\3. Grover\Bases\10. Etiquetas\solicitud etiquetas'
    dir_file = os.listdir(path)
    list_files=[]
    
    for file in dir_file:
        name_file = os.path.join(path, file)
        df_file = pd.read_excel(name_file)
        df_file['date'] = file
        list_files.append(df_file)
    
    df = pd.concat(list_files)
    
    return (df)
    
def generate_report_etiquetas(day_report, month_report, year_report):
    text="""
    SELECT      *
    FROM        data_sinfin.gestion
    WHERE       "ENTIDAD_ID" = 'GROVER' AND "ID_EFECTO" = 'UP-Dispositivo'  AND DATE("HISTORY_DATE") BETWEEN '{}'  AND '{}'
    """.format(date_init, date_end)
    df_request_devolution = pd.read_sql_query(text, engine_local)
    
    df_etiquetas = read_file_etiquetas()
    df_etiquetas = df_etiquetas.drop_duplicates(subset='ACCOUNT_NUMBER')
    
    
    
    efecto = df_request_devolution.groupby("ID_EFECTO").agg(Q = ('ID_EFECTO', 'count'))
    print(f'Se enviaran {len(efecto)} solicitudes de etiquetas.')
    
    df_request_devolution = df_request_devolution.sort_values(by='HISTORY_DATE', ascending=True)
    df_request_devolution = df_request_devolution.drop_duplicates(subset='ACCOUNT_NUMBER')
    columns_devolution = ['ACCOUNT_NUMBER', 'IDENTIFICACION','HISTORY_DATE', 'TELEPHONE']
    df_request_devolution = df_request_devolution[columns_devolution]
    name_file = fr'Z:\2. Carteras\3. Grover\Bases\10. Etiquetas\solicitud etiquetas_{day_report}{month_report}{year_report}.xlsx'
    
    
    df_etiquetas_merge = pd.merge(df_etiquetas, df_request_devolution, on= 'ACCOUNT_NUMBER', how= "left", indicator=True)
    df_etiquetas_merge.to_excel('eti.xlsx', index=False)
    df_request_devolution.to_excel(name_file, sheet_name='Etiquetas', index=False)


df_gestion = df_gestion.sort_values(by=["ACCOUNT_NUMBER", "JERARQUIA"], ascending=[True, True])
df_gestion = df_gestion.drop_duplicates(subset='ACCOUNT_NUMBER')

dictionary_concept = {
    "Contacto indirecto": ["LLAMADA SALIENTE 3RD PARTY", "LSTP", "Outbound - Contacto con Tercero"],
    "CI-Contesta tercero": ["LLAMADA SALIENTE 3RD PARTY", "LSTP", "Outbound - Contacto con Tercero"],
    "Continued call": ["LLAMADA SALIENTE NO CONTESTA", "LSNC", "No answer"],
    "CI-Corte rediscar": ["LLAMADA SALIENTE NO CONTESTA", "LSNC", "No answer"],
    "UP-En negociacion": ["LLAMADA SALIENTE RIGHT PARTY", "LSRP", "Outbound - Contacto con Titular"],
    "CI-Mensaje de voz": ["SMS AMISTOSO", "SMAM", "Mensaje de Texto"],
    "No contacto": ["LLAMADA SALIENTE NO CONTESTA", "LSNC", "No answer"],
    "NC-No contesta": ["LLAMADA SALIENTE NO CONTESTA", "LSNC", "No answer"],
    "UP-Promesa de pago": ["ACUERDO DE PAGO", "ACPG", "Payment Agreement"],
    "UN-Reclamacion": ["LLAMADA SALIENTE RIGHT PARTY", "LSRP", "Outbound - Contacto con Titular"],
    "UN-Renuente": ["LLAMADA SALIENTE RIGHT PARTY", "LSRP", "Outbound - Contacto con Titular"],
    "UN-Telefono no pertenece": ["LLAMADA SALIENTE 3RD PARTY", "LSTP", "Outbound - Contacto con Tercero"],
    "Util negativo": ["SMS AMISTOSO", "SMAM", "Mensaje de Texto"],
    "Util positivo": ["PLAN DE PAGOS", "PLPG", "Long term Agreement"],
    "UP-Volver a llamar": ["SMS AMISTOSO", "SMAM", "Mensaje de Texto"],
    "UP-Ya pago": ["ACUERDO DE PAGO", "ACPG", "Payment Agreement"],
    "UN-Cliente cuelga": ["LLAMADA SALIENTE CLIENTE CUELGA", "LSCC", "Outbound - Cliente Cuelga Exposión"],
    "Dispositivo": ["SOLICITUD DE ETIQUETA", "LSSE", "Outbound -Solicitud Devolucion de Equipo"],
    "Intento maquina": ["LLAMADA SALIENTE MAQUINA", "LSRM", "Outbound - Maquina No answer"],
    "Intento maquina incidencia": ["LLAMADA SALIENTE INCIDENCIA CS", "LSICS", "Outbound - Incidencia"]
}

def comparate(text, dictionary):
    
    for key, value in dictionary.items():
        if text == key:
            return value[2], value[1]
        
    return "No answer","LSNC"
    
df_gestion['HISTORY_DATE'] = pd.to_datetime(df_gestion['HISTORY_DATE'])

df_gestion['Fecha Accion'] = df_gestion['HISTORY_DATE'].dt.strftime('%d/%m/%Y')
df_gestion['Hora'] = df_gestion['HISTORY_DATE'].dt.strftime('%H:%M:%S')
df_gestion.to_excel('gestion.xlsx', index=False)
df_gestion[['Texto', 'Actuacion - Accion']]  = df_gestion['ID_EFECTO'].apply(lambda x: pd.Series(comparate(x, dictionary_concept)))

df_gestion = df_gestion.drop(columns=['ID_EFECTO',	'OBSERVACION',	'HISTORY_DATE',	'JERARQUIA'])
df_gestion = df_gestion.rename(columns = {'ACCOUNT_NUMBER' : 'Referencia'})

df_obligations = pd.read_sql_query(text_query_obligations, engine_local)

df_report = pd.merge(df_obligations, df_gestion, how='left', right_on='Referencia', left_on='ACCOUNT_NUMBER', indicator=True)
columns_df_report = ['Referencia',	'Fecha Accion',	'Hora',	'Texto',	'Actuacion - Accion']
df_asignation = pd.read_excel(r'Z:\2. Carteras\3. Grover\Bases\1. Asignación\Asignación.xlsx')
df_exclusion = pd.read_excel(r'Z:\2. Carteras\3. Grover\Bases\3. Exclusiones\Exclusiones.xlsx')


def update_machine(row, date_init, date_end):
    
    def random_date(date_init, date_end):
        return date_init + timedelta(days=np.random.randint(0, (date_end - date_init).days))

    def random_time():
        return f"{np.random.randint(9, 21):02d}:{np.random.randint(0, 60):02d}:{np.random.randint(0, 60):02d}"
    
    if pd.isnull(row['Fecha Accion']):
        #row['Referencia'] = row['ACCOUNT_NUMBER']
        row['Texto'] = 'LLAMADA SALIENTE MAQUINA'
        row['Actuacion - Accion'] = 'LSRM'
        date_init = pd.to_datetime(date_init)
        date_end = pd.to_datetime(date_end)
        row['Fecha Accion'] = random_date(date_init, date_end).strftime('%d/%m/%Y')
        row['Hora'] = random_time()
    return row


df_report = df_report[columns_df_report]
df_report = df_report.dropna()
df_report = df_report.drop_duplicates(subset='Referencia')
df_merge = pd.merge(df_report, df_asignation, left_on='Referencia', right_on='Subscription Sf Id', how="right", indicator=True)
df_merge = df_merge[df_merge['_merge'] == 'right_only']
df_cases_machine = df_merge['Subscription Sf Id'].to_frame(name='Referencia')
df_report = pd.concat([df_cases_machine, df_report], ignore_index=True)
df_report = df_report.apply(lambda row:update_machine(row, date_init, date_end), axis=1)
df_report = pd.merge(df_report, df_exclusion, left_on='Referencia', right_on='SUSCRIPCION', how="left", indicator=True)
df_report = df_report[df_report['_merge'] == 'left_only']
df_report =df_report.drop(columns=['SUSCRIPCION',	'NOMBRECLIENTE','FECHA BAJA','MOTIVO BAJA',	'RAZON BAJA', '_merge'])


date_init = pd.to_datetime(date_init)
day_report = date_init.day
month_report = date_init.month
year_report = date_init.year
name_report = os.path.join(r'Z:\2. Carteras\3. Grover\Bases\9. Reportes',  f'GestionesSynerjoy_{day_report}{month_report}{year_report}.xlsx')
df_report.to_excel(name_report, index=False)

print (f'fecha fin: {date_end}')
generate_report_etiquetas(day_report, month_report, year_report)