import pandas as pd
from DB.connect import conect_db
from DB.query import read_nomina

engine, engine_local = conect_db()

text_query = read_nomina()

df_nomina_sql = pd.read_sql_query(text_query, engine_local)
df_nomina_share = pd.read_excel(r'C:\Users\jherrera\OneDrive - Synerjoy BPO SAS\Nomina\Nomina.xlsx')


df_nomina_share['Identificacion']=df_nomina_share['Identificacion'].astype(str)
df_nomina_sql['identificacion']=df_nomina_sql['identificacion'].astype(str)

df_new_asesor = pd.merge(df_nomina_sql, df_nomina_share, left_on='identificacion', right_on='Identificacion', how='outer', indicator=True)

df_upload = df_new_asesor[df_new_asesor['_merge'] == 'right_only']
df_upload['Nombre']=(df_upload['Nombre']).str.upper()

columns=[
    'identificacion', 
    'nombre', 
    'fecha_nacimiento', 
    'localidad', 
    'barrio', 
    'direccion', 
    'movil', 
    'mail', 
    'eps', 
    'fecha_ingreso', 
    'salario', 
    'id_tipo_contrato', 
    'tipo_contrato', 
    'fecha_vencimiento', 
    'id_estado_gestor', 
    'estado_gestor', 
    'fecha_retiro', 
    'coordinadora', 
    'sucursal', 
    'genero', 
    'cargo', 
    'texto1'
]

df_data_upload = pd.DataFrame(columns=columns)

column_maping = {
    'Identificacion': 'identificacion',
    'Nombre':'nombre', 
    'Fecha_nacimiento':'fecha_nacimiento', 
    'Localidad':'localidad', 
    'Barrio':'barrio', 
    'Direccion':'direccion', 
    'Movil':'movil', 
    'Mail':'mail', 
    'EPS':'eps', 
    'Fecha_Ingreso':'fecha_ingreso', 
    'Salario':'salario', 
    'ID_Tipo_Contrato':'id_tipo_contrato', 
    'Fecha_Vencimiento':'fecha_vencimiento', 
    'ID_Estado_Gestor':'id_estado_gestor', 
    'Fecha_Retiro':'fecha_retiro', 
    'Coordinadora':'coordinadora', 
    'Sucursal':'sucursal', 
    'Genero':'genero', 
    'Cargo':'cargo'
}

df_user_sinfin = pd.DataFrame(columns=['identificacion', 'loguin'])
df_user_sinfin['identificacion']=df_upload['Identificacion']
df_user_sinfin['loguin']=df_upload['Usuario Sinfin 1']

#'':'tipo_contrato', 
#'':'estado_gestor', 
for old_col, new_col in column_maping.items():
    if old_col in df_upload.columns:
        df_data_upload[new_col] = df_upload[old_col]
        
        
i= int(input('ingrese 1'))
if i == 1:
    df_data_upload.to_sql('nomina', engine_local, schema='data_sinfin', if_exists='append', index=False)

df_user_sinfin.to_sql('user_sinfin', engine_local, schema='data_sinfin', if_exists='append', index=False)


print(df_data_upload)
