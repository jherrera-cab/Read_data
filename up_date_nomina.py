import pandas as pd
from DB.query import query_nomina
import re


def update_data_nomina(engine_local):
    df_nomina = pd.read_excel(r'C:\Users\jherrera\OneDrive - Synerjoy BPO SAS\Documentos\Nomina Nextcore\nomina.xlsx') 
    df_nomina_db = pd.read_sql_query(query_nomina(), engine_local)
    #df_nomina.columns = df_nomina.columns.str.strip().str.replace('"', '')  
    
      
    df_nomina['Identificacion'] = df_nomina['Identificacion'].astype(str)
    df_nomina_merge = pd.merge(df_nomina, df_nomina_db, left_on='Identificacion', right_on='identificacion', how='left', indicator=True)
    
    for col in df_nomina_merge.select_dtypes(include=['datetime64[ns]']):
        df_nomina_merge[col] = df_nomina_merge[col].dt.tz_localize(None)
        
    df_new_nomina = df_nomina_merge[df_nomina_merge['_merge'] == 'left_only']
    df_user_sinfin = df_new_nomina[['Identificacion', 'Usuario Sinfin 1']]
    #df_user_sinfin['field_16'] = df_user_sinfin['field_16'].str.lower()
    df_user_sinfin = df_user_sinfin.rename(columns={'Identificacion' : 'identificacion', 'Usuario Sinfin 1':'loguin'})
    df_user_sinfin['identificacion'] = df_user_sinfin['identificacion'].astype(str)

    df_new_nomina[['texto1', 'ID_COORDINADOR', 'ID_CARTERA']] = None
    list_columns_nomina = {'Identificacion':'identificacion',	
        'Nombre':'nombre',
        'Fecha_nacimiento' : 'fecha_nacimiento',
        'Localidad' : 'localidad',
        'Barrio' : 'barrio',
        'Direccion' : 'direccion',
        'Movil' : 'movil',
        'Mail' : 'mail',
        'EPS' : 'eps',
        'Fecha_Ingreso' : 'fecha_ingreso',
        'Salario': 'salario',
        #'Fecha_Vencimiento' : 'id_tipo_contrato',
        'Fecha_Vencimiento' : 'fecha_vencimiento',
        'ID_Estado_Gestor': 'estado_gestor',
        #'ID_Estado_Gestor': 'id_estado_gestor',
        'Fecha_Retiro' : 'fecha_retiro',
        'Coordinadora' : 'coordinadora',
        'Sucursal' : 'sucursal',
        'Genero' : 'genero',
        #'field_24' : 'cargo',	
        #'texto1' : 'texto1',
        #'ID_COORDINADOR' : 'ID_COORDINADOR',
        'ID_Cartera'  : 'ID_CARTERA'}
        
    df_new_nomina =df_new_nomina[list(list_columns_nomina.keys())]
    df_new_nomina = df_new_nomina.rename(columns=list_columns_nomina)
    
    def extract_value_re(row):
        patron = r'"Value":"(.*?)"'
        resultado = re.search(patron, row)
        return resultado.group(1) if resultado else None
    
    df_new_nomina['estado_gestor'] = df_new_nomina['estado_gestor'].apply(extract_value_re)
    #df_new_nomina['ID_CARTERA'] = df_new_nomina['ID_CARTERA'].apply(extract_value_re)
    
    def cartera_id (row):
        if row == 'NATURGY':
            row = 1
            return row
        else:
            row = 2
            return row
        
    def coordinador_id (row):
        if row == 'JONATHAN STEVENS HERRERA CABRERA':
            row = 1
            return row
        else:
            row = 2
            return row    
        
    df_new_nomina['ID_CARTERA'] = df_new_nomina['ID_CARTERA'].apply(cartera_id)
    #df_new_nomina['ID_COORDINADOR'] = df_new_nomina['ID_COORDINADOR'].apply(coordinador_id)

    df_new_nomina['movil'] = pd.to_numeric(df_new_nomina['movil'], errors='coerce')
    df_new_nomina['salario'] = pd.to_numeric(df_new_nomina['salario'], errors='coerce')
    df_new_nomina['ID_COORDINADOR'] = 3
    df_new_nomina['ID_CARTERA'] = 1
    df_new_nomina['estado_gestor'] = 'Activo'
    df_new_nomina['cargo'] = 'Gestor'
    df_new_nomina['coordinadora'] = 'JONATHAN S. HERRERA CABRERA'

    df_new_nomina.to_sql('nomina', engine_local, if_exists='append', index=False, schema='data_sinfin')
    
    df_user_sinfin.to_sql('user_sinfin', engine_local, if_exists='append', index=False, schema='data_sinfin')
 