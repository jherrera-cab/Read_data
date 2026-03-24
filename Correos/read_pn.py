import sys
import os
import win32com.client
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy.dialects.postgresql import insert
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from DB.connect import conect_db


engine, engine_local = conect_db()

outlook = win32com.client.Dispatch("Outlook.Application")
namespace = outlook.GetNamespace("MAPI")
account_legal = "legal@synerjoy.es"
account_etika = "legal@etika-collection.com"

root_legal = namespace.Folders[account_legal]
inbox_legal = root_legal.Folders["Bandeja de entrada"]

root_etika = namespace.Folders[account_etika]
inbox_etika = root_etika.Folders["Bandeja de entrada"]


def print_folders():
    print_folder = int(input(print(f"Quiere imprimir carpetas?: (1=Sí, 0=No)")))
    items_messages = {}
    
    if print_folder == 1:
        roots = [
            {"raiz":root_legal, "inbox": inbox_legal},
            {"raiz":root_etika, "inbox": inbox_etika}
                 ]
        
        for r in roots:
            buzon = r["raiz"]
            inbox_r = r["inbox"]
            
            print(f"\n" + "="*30)
            print(f"ANALIZANDO CUENTA: {buzon.Name}")
            print(f"="*30 + "\n")
            
            for f in buzon.Folders:
                print(f"Carpeta Raíz: {f.Name}")
            
            for f in inbox_r.Folders:
                print(f"Subcarpeta de Inbox: {f.Name}")
                
            messages_inbox = inbox_r.Items
            print(f"Mensajes encontrados en BANDEJA DE ENTRADA: {messages_inbox.Count}")
            
            info_messages = read_data(messages_inbox, "Bandeja de entrada", buzon.Name)
            items_messages[buzon.Name] = pd.DataFrame(info_messages)
    else:
        print("chaito")
    return items_messages

def read_data(messages, folder_name, buzon_name):
    local_request = []
    for message in messages:
        try:
            if message.Class == 43:
                fecha_outlook = message.ReceivedTime
                fecha_dt = fecha_outlook.replace(tzinfo=None)
                
                # 2. Sumamos las 6 horas de forma segura
                fecha_dt = fecha_dt + timedelta(hours=6)
                
                """fecha_outlook = message.ReceivedTime
                # Convertimos a string y luego a datetime nativo de Python para limpiar la zona horaria
                fecha_dt = datetime(
                    fecha_outlook.year, 
                    fecha_outlook.month, 
                    fecha_outlook.day, 
                    fecha_outlook.hour, 
                    fecha_outlook.minute, 
                    fecha_outlook.second
                )"""
                
                data = {
                    "ID_Hilo": message.ConversationID,
                    "ID_Unico": message.EntryID,
                    "Buzon": message.SenderEmailAddress,
                    "De": message.SenderName,
                    "Asunto": message.Subject,
                    "Recibido": fecha_dt,
                    "Dia": fecha_dt.day,
                    "Cuerpo": message.Body,
                    "Leido": not message.UnRead,
                    "Carpeta_Origen": folder_name ,
                    "Correo":buzon_name
                }
                local_request.append(data)
                
        except Exception as e:
            print(f"Error al procesar un mensaje: {e}")
            continue
    return local_request

def manipulation(df):
    
    df["Q"] = df.groupby("Buzon", sort=False)["Buzon"].transform("count")
    df.sort_values(by=["Recibido","Buzon","Q"], ascending=True, inplace=True)
    
    return df

def upsert_method(table, conn, keys, data_iter):
        data = [dict(zip(keys, row)) for row in data_iter]
        insert_stmt = insert(table.table).values(data)
        
        update_dict = {
            "gestor": insert_stmt.excluded.gestor,
            "Fecha_asignacion": insert_stmt.excluded.Fecha_asignacion
        }
        
        upsert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=['ID_Unico'],
            set_=update_dict
        )
        
        conn.execute(upsert_stmt)
        
def load_to_postgres(df, engine):
    table_name = "mail_pnitalia"
    df_to_upload = df.copy()
    
    try:
        df_to_upload.to_sql(
            name=table_name, 
            con=engine, 
            if_exists='append', 
            index=False, 
            schema="builder",
            chunksize=500,
            method=upsert_method)
        print(f"Datos cargados exitosamente en la tabla {table_name}.")
    except Exception as e:
        print(f"Error al cargar los datos en la tabla {table_name}: {e}")

def task_distribution(df):
    df.to_excel(r"C:\Users\jherrera\Desktop\task_distirbution.xlsx", index=False)
    managers = ["XIMENA ROSAS MATAPI", "MARIA PAULA JIMENEZ RODRIGUEZ", "JAUN CAMILO MOZO VASQUEZ"]
    max_mail = 82
    tolerance = 0
    limit = max_mail + tolerance
    asignations = {}
    
    gestor_act_idx = 0
    carga_gestores = {m: 0 for m in managers}
    
    grupos = df.groupby("Buzon", sort=False)
    
    for remitente, filas in grupos:
        cantidad_block = filas['Q'].iloc[0]
        gestor_name = managers[gestor_act_idx]

        if carga_gestores[gestor_name] + cantidad_block > limit:
            gestor_act_idx += 1
            
            if gestor_act_idx >= len(managers):
                print("Todos los gestores han alcanzado el límite.")
                break
            gestor_name = managers[gestor_act_idx]
            
        for id_unico in filas['ID_Unico']:
            asignations[id_unico] = gestor_name
        
        carga_gestores[gestor_name] += cantidad_block
            
    df['gestor'] = df['ID_Unico'].map(asignations)
    return df, carga_gestores 
    
def read_task_run(engine, df):
    
    df_mail = df['ID_Unico']
    ids = ",".join([f"'{str(i)}'" for i in df_mail])
    query_db = f"""
                SELECT  "ID_Unico",
                        gestor,
                        "Fecha_asignacion"   
            FROM builder.mail_pnitalia   
            WHERE   "ID_Unico" not in ({ids})
    """
    
    
    df_query_db = pd.read_sql_query(query_db, engine)
    df_nuevos = df[~df['ID_Unico'].isin(df_query_db['ID_Unico'])]
    df_nuevos['gestor'] = None
    df_nuevos['Fecha_asignacion'] = None
    df_nuevos["ID_Unico"].to_csv('datos.csv')
    load_to_postgres(df_nuevos,engine)
    
    query = """SELECT  "ID_Unico",
                        gestor,
                        "Fecha_asignacion"   
            FROM builder.mail_pnitalia 
            WHERE gestor IS NULL;"""
    task_run = pd.read_sql_query(query, engine)
    
    
    
    
    try:
        if task_run.empty:
            return df
        else:
            df_clean = df.merge(task_run, on="ID_Unico", how="right", indicator=True)

            df_clean = df_clean[df_clean['_merge'] == 'both'].drop(columns=['_merge'])
    except Exception as e:
        print(f"Error al cruzar nuevos correos: {e}")
    
    return df_clean
    
def save_tasks():
    print("Carga por gestor:", carga)
    date_file = datetime.now().strftime("%Y%m%d")
    condition_date = asignation["gestor"].notnull()
    asignation.loc[condition_date, "Fecha_asignacion"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    asignation.to_excel(fr"Z:\2. Equipo Bogotá\1. Agentes\PN Italia\Buzon_PN_"+date_file+".xlsx", index=False)
 
messages_inbox = print_folders()

df_result = pd.concat(messages_inbox.values(), ignore_index=True)
   
df_result = manipulation(df_result)

df_result_clean =read_task_run(engine_local, df_result)

assign = int(input("¿Realizar asignación de tareas? (1=Sí, 0=No): "))
if assign == 1:
    asignation, carga = task_distribution(df_result_clean)
    
    save_tasks()
    load_to_postgres(df_result_clean, engine_local)
else:
    load_to_postgres(df_result_clean, engine_local)
