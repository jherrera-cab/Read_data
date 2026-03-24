from sqlalchemy import text


def gestion_db_external(date_query):
      
    table_gestion=(
        "public.tbgestion_consolidado_bogota",
		"public.tbgestion_consolidado_cali",
		"public.tbgestion_consolidado_caribe",
		"public.tbgestion_offshoring"    
    )
        
    query = {}
    
    for table in table_gestion:
        read_gestion = """
                SELECT
                    "ID_GESTION",
                    "BATCH_ID",
                    "ENTIDAD_ID",
                    "IDENTIFICACION",
                    "GESTOR_ID",
                    "HISTORY_DATE",
                    "HISTORY_DATE_END",
                    "ID_ACCION",
                    "ID_EFECTO",
                    "ID_CONTACTO",
                    "ID_SUBEFECTO",
                    "ID_REACCION",
                    "OBSERVACION",
                    "NEXT_ACTIVITY_DATE",
                    "TELEPHONE",
                    "ACCOUNT_NUMBER",
                    "REASON_ID",
                    "CALL_ID",
                    "SMS_ID",
                    "TEXT1",
                    "TEXT2",
                    "TEXT3",
                    "TEXT4",
                    "TEXT5",
                    "ID_OBLIG",
                    "ID_PROMESA",
                    "MAIN_ID_GESTION",
                    "STATE_DEBTOR"
                FROM    {}
                WHERE   DATE("HISTORY_DATE")= '{}'
        """.format(table, date_query)
        
        query[table] = read_gestion
        print(f'Consulta realizada para la tabla: {table} del día: {date_query}')
    return query


def promises_db_external(date_query):
    table_promises=(
        'public.tbpromesa_consolisado_bogota',
        'public.tbpromesa_consolisado_caribe',
        'public.tbpromesa_offshoring',
        'public.tbpromesa_consolisado_cali'
    )
    
    query={}
    
    for table in table_promises:

        read_promises = '''
            SELECT         
                "ID_PROMESA",
                "BATCH_ID",
                "ENTIDAD_ID",
                "IDENTIFICACION",
                "HISTORY_DATE",
                "GESTOR_ID",
                "ACCOUNT_NUMBER",
                "PROMISE_NEXT_DATE",
                "PROMISE_NEXT_AMOUNT",
                "TIPO_PAGO",
                "ID_OBLIG"
            FROM        {}
            WHERE       DATE("HISTORY_DATE") = '{}'
        '''.format(table, date_query)
        
        query[table]=read_promises
    
    return query
    

def transform_data():    

    querys=[
        text(f"""
            UPDATE data_sinfin.gestion
            SET EFECTO = "ID_CONTACTO"
            WHERE "ENTIDAD_ID" = 'NATURA2';
            """),
        text("""
            UPDATE data_sinfin.gestion
            SET EFECTO = "ID_EFECTO"
            WHERE "ENTIDAD_ID" = 'NATURA2' AND "ID_CONTACTO" IS NULL;
            """),
        text("""
            UPDATE data_sinfin.gestion
            SET EFECTO = "ID_EFECTO"
            WHERE EFECTO IS NULL;
            """),
        text("""
            UPDATE data_sinfin.gestion
            SET "LLAVE_GESTION" = CONCAT("ENTIDAD_ID", '-', EFECTO)
            WHERE "LLAVE_GESTION" IS NULL;
        """),
        text("""
             UPDATE 	data_sinfin.gestion AS A
            SET			"STATE_DEBTOR" = B."EFECTO"
            FROM		data_sinfin.state_offshoring AS B 
            WHERE		A."STATE_DEBTOR" = B."ESTADO"
             """)
        
    ]
    

    return querys


def update_ultimate_efect():
    querys=[
        text("""
            CREATE TEMPORARY TABLE "Todas_gestiones" AS
            SELECT		A."ENTIDAD_ID", 
                        A."ACCOUNT_NUMBER",
                        A."TELEPHONE",
                        A."IDENTIFICACION",
                        A."GESTOR_ID",
                        A."HISTORY_DATE",
                        A."ID_ACCION",
                        A."ID_EFECTO",
                        A."ID_CONTACTO",
                        A."LLAVE_GESTION",
                        B."JERARQUIA"
            FROM		data_sinfin.gestion AS A
            INNER JOIN	data_sinfin.tipo_contacto AS B
            ON 			A."LLAVE_GESTION" = B."LLAVE"
            ORDER BY	"HISTORY_DATE" DESC;
             """),
        text("""
            WITH cte AS (
            SELECT ROW_NUMBER() OVER (PARTITION BY "ACCOUNT_NUMBER" ORDER BY "ACCOUNT_NUMBER") AS row_number,
                    CTID AS ctid
            FROM "Todas_gestiones"
            )
            DELETE FROM "Todas_gestiones"
            WHERE CTID IN (SELECT ctid FROM cte WHERE row_number > 1);
             """),
        text("""
            BEGIN;
             """),
        text("""
            INSERT INTO data_sinfin.mejor_ultimo_efecto (
            "ACCOUNT_NUMBER" ,
            "ULTIMO_EFECTO" ,
            "ULTIMO_GESTOR" ,
            "ULTIMO_CONTACTO" ,
            "ULTIMO_TELEFONO" 
            )
            SELECT 
                    "ACCOUNT_NUMBER" ,
                    "ID_EFECTO" ,
                    "GESTOR_ID" ,
                    "HISTORY_DATE" ,
                    "TELEPHONE"
            FROM 	"Todas_gestiones"
            ON CONFLICT ("ACCOUNT_NUMBER") DO UPDATE SET
                    "ULTIMO_EFECTO" 	= EXCLUDED."ULTIMO_EFECTO" ,
                    "ULTIMO_GESTOR" 	= EXCLUDED."ULTIMO_EFECTO" ,
                    "ULTIMO_CONTACTO" 	= EXCLUDED."ULTIMO_CONTACTO" ,
                    "ULTIMO_TELEFONO" 	= EXCLUDED."ULTIMO_TELEFONO" ;

            COMMIT;

             """),
        text("""
            UPDATE		data_sinfin.mejor_ultimo_efecto
            SET			"DIAS_GESTION"= DATE_PART('DAY', CURRENT_DATE - "ULTIMO_CONTACTO")
            WHERE		"DIAS_GESTION" IS NULL;
             """),
        text("""
            DROP TABLE "Todas_gestiones"
             """),
        
    ]
    return querys


def update_top_efect():
    querys=[
        text("""
            CREATE TEMPORARY TABLE "Todas_gestiones" AS
            SELECT		A."ENTIDAD_ID", 
                        A."ACCOUNT_NUMBER",
                        A."TELEPHONE",
                        A."IDENTIFICACION",
                        A."GESTOR_ID",
                        A."HISTORY_DATE",
                        A."ID_ACCION",
                        A."ID_EFECTO",
                        A."ID_CONTACTO",
                        A."LLAVE_GESTION",
                        B."JERARQUIA"
            FROM		data_sinfin.gestion AS A
            INNER JOIN	data_sinfin.tipo_contacto AS B
            ON 			A."LLAVE_GESTION" = B."LLAVE"
            ORDER BY	"HISTORY_DATE" DESC;
            """),      
        text("""
            WITH cte AS (
            SELECT ROW_NUMBER() OVER (PARTITION BY "ACCOUNT_NUMBER" ORDER BY "JERARQUIA") AS row_number,
                    CTID AS ctid
            FROM "Todas_gestiones"
            )
            DELETE FROM "Todas_gestiones"
            WHERE CTID IN (SELECT ctid FROM cte WHERE row_number > 1);
        """),      
        text("""
            BEGIN;
        """),      
        
        text("""    
            INSERT INTO data_sinfin.mejor_ultimo_efecto (
            "ACCOUNT_NUMBER" ,
            "MEJOR_EFECTO" ,
            "MEJOR_GESTOR" ,
            "MEJOR_CONTACTO" ,
            "MEJOR_TELEFONO" 
            )
            SELECT 
                    "ACCOUNT_NUMBER" ,
                    "ID_EFECTO" ,
                    "GESTOR_ID" ,
                    "HISTORY_DATE" ,
                    "TELEPHONE"
            FROM 	"Todas_gestiones"
            ON CONFLICT ("ACCOUNT_NUMBER") DO UPDATE SET
                    "MEJOR_EFECTO" 	    = EXCLUDED."MEJOR_EFECTO" ,
                    "MEJOR_GESTOR" 	    = EXCLUDED."MEJOR_EFECTO" ,
                    "MEJOR_CONTACTO" 	= EXCLUDED."MEJOR_CONTACTO" ,
                    "MEJOR_TELEFONO" 	= EXCLUDED."MEJOR_TELEFONO" ;
        """),      
        text("""
            COMMIT;
        """),      
        text("""
            UPDATE		data_sinfin.mejor_ultimo_efecto
            SET			"DIAS_GESTION"= DATE_PART('DAY', CURRENT_DATE - "ULTIMO_CONTACTO")
            WHERE		"DIAS_GESTION" IS NULL; 
        """),      
        text("""
            DROP TABLE "Todas_gestiones"
            
        """)
              
    ]
    return querys


def transform_liquidation():
    querys=[
        text("""
            CREATE TEMPORARY TABLE "LIQUIDACION" (
                    "ACCOUNT_NUMBER" text,
                    "ENTIDAD_ID" TEXT,
                    date_entered timestamp without time zone,
                    "PAYMENT_DATE" timestamp without time zone,
                    "PAYMENT_AMOUNT" numeric,
                    "HISTORY_DATE" timestamp without time zone,
                    "PROMISE_NEXT_DATE" timestamp without time zone,
                    "PROMISE_NEXT_AMOUNT" text,
                    "GESTOR_PROMESA" text,
                    "DIAS_GESTION" integer,
                    "GESTOR_PAGO" text,
                    "FECHA_GESTION_PAGO" timestamp without time zone,
                    "EFECTO_GESTION_PAGO" text,
                    "ESTADO_PROMESA" text,
                    "MEJOR_EFECTO" TEXT,
                    "MEJOR_GESTOR" TEXT,
                    "MEJOR_FECHA" timestamp without time zone,
                    "JERARQUIA_MEJOR" INTEGER,
                    "ID_PROMESA" TEXT
            );
             """),
        text("""
            INSERT INTO "LIQUIDACION" (
                "ACCOUNT_NUMBER",
                "ENTIDAD_ID",
                date_entered,
                "PAYMENT_DATE",
                "PAYMENT_AMOUNT",
                "HISTORY_DATE",
                "PROMISE_NEXT_DATE",
                "PROMISE_NEXT_AMOUNT",
                "GESTOR_PROMESA",
                "ID_PROMESA"
            )
            SELECT		B."ACCOUNT_NUMBER",
                        B."ENTIDAD_ID",
                        date_entered,
                        "PAYMENT_DATE",
                        "PAYMENT_AMOUNT",
                        to_date(A."HISTORY_DATE",'yyyy-mm-dd'),
                        to_date("PROMISE_NEXT_DATE",'yyyy-mm-dd'),
                        "PROMISE_NEXT_AMOUNT",
                        "GESTOR_ID",
                        A."ID_PROMESA"
            FROM		data_sinfin.pagos AS B
            LEFT JOIN 	data_sinfin.promesas AS A
            ON 			A."ACCOUNT_NUMBER" = B."ACCOUNT_NUMBER";
             """),

        text("""
            UPDATE 		"LIQUIDACION"
            SET			"DIAS_GESTION" = DATE_PART('DAY',"PAYMENT_DATE" - "HISTORY_DATE" );
             """),
        text("""
            UPDATE		"LIQUIDACION"
            SET			"HISTORY_DATE" = NULL,
                        "PROMISE_NEXT_DATE" = NULL,
                        "PROMISE_NEXT_AMOUNT" = NULL,
                        "GESTOR_PROMESA" = NULL,
                        "DIAS_GESTION" = NULL
            WHERE		"DIAS_GESTION" < 0;
             """),
        text("""
            CREATE TEMPORARY TABLE "ESTADO_PROMESAS"(
                        "ACCOUNT_NUMBER" text,
                        "ID_PROMESA" TEXT,
                        "ENTIDAD_ID" text,
                        "GESTOR_ID" text,
                        "HISTORY_DATE" timestamp without time zone,
                        "PROMISE_NEXT_DATE" timestamp without time zone,
                        "PROMISE_NEXT_AMOUNT" text,
                        "ESTADO_PROMESA" text
            );
             """),
        text("""
            INSERT INTO "ESTADO_PROMESAS"(
                        "ACCOUNT_NUMBER",
                        "ID_PROMESA",
                        "ENTIDAD_ID",
                        "GESTOR_ID",
                        "HISTORY_DATE",
                        "PROMISE_NEXT_DATE",
                        "PROMISE_NEXT_AMOUNT"
            )
            SELECT 		"ACCOUNT_NUMBER",
                        "ID_PROMESA",
                        "ENTIDAD_ID",
                        "GESTOR_ID",
                        to_date("HISTORY_DATE", 'yyyy-mm-dd'),
                        to_date("PROMISE_NEXT_DATE", 'yyyy-mm-dd'),
                        "PROMISE_NEXT_AMOUNT"
            FROM		data_sinfin.promesas;
             """),
        text("""
            UPDATE		data_sinfin.promesas
            SET			"FECHA" = DATE("HISTORY_DATE");
             """),
        text("""
            UPDATE		data_sinfin.promesas 
            SET			"FECHA"=to_date("HISTORY_DATE", 'yyyy-mm-dd');
             """),
        text("""
            UPDATE		data_sinfin.promesas
            SET			"ESTADO_PROMESA" =  CASE
                                                WHEN (CURRENT_DATE - "FECHA") >= 19 THEN 'VENCIDA'
                                                WHEN (CURRENT_DATE - "FECHA") >= 10 THEN 'BROKEN'
                                                ELSE 'VIGENTE'
                                            END;
             """),
        text("""
            UPDATE 		"LIQUIDACION" AS A
            SET			"MEJOR_EFECTO" 	= B."MEJOR_EFECTO",
                        "MEJOR_GESTOR"	= B."MEJOR_GESTOR",
                        "MEJOR_FECHA"	= B."MEJOR_CONTACTO",
                        "JERARQUIA_MEJOR" = B."JERARQUIA_MEJOR"
            FROM		data_sinfin.mejor_ultimo_efecto AS B
            WHERE		A."ACCOUNT_NUMBER" = B."ACCOUNT_NUMBER";
             """),
        text("""
            UPDATE		"LIQUIDACION"
            SET			"GESTOR_PAGO"= "GESTOR_PROMESA",
                        "FECHA_GESTION_PAGO"= "PROMISE_NEXT_DATE",
                        "EFECTO_GESTION_PAGO"= 'PROMESA DE PAGO';
             """),
        text("""
            UPDATE		"LIQUIDACION"
            SET			"GESTOR_PAGO"= "MEJOR_GESTOR",
                        "FECHA_GESTION_PAGO"= "MEJOR_FECHA",
                        "EFECTO_GESTION_PAGO"= "MEJOR_EFECTO"
            WHERE		"GESTOR_PROMESA" IS NULL;
             """),
        text("""
            UPDATE		"LIQUIDACION"
            SET			"GESTOR_PAGO"= NULL,
                        "FECHA_GESTION_PAGO"= NULL,
                        "EFECTO_GESTION_PAGO"= NULL
            WHERE		"JERARQUIA_MEJOR" > 2;
             """),
        text("""
            TRUNCATE TABLE data_sinfin.liquidacion;
             """),
        text("""
            INSERT INTO data_sinfin.liquidacion (
                        "ACCOUNT_NUMBER" ,
                        "ENTIDAD_ID" ,
                        date_entered ,
                        "PAYMENT_DATE" ,
                        "PAYMENT_AMOUNT" ,
                        "HISTORY_DATE" ,
                        "PROMISE_NEXT_DATE" ,
                        "PROMISE_NEXT_AMOUNT" ,
                        "GESTOR_PROMESA" ,
                        "DIAS_GESTION" ,
                        "GESTOR_PAGO" ,
                        "FECHA_GESTION_PAGO" ,
                        "EFECTO_GESTION_PAGO" ,
                        "ESTADO_PROMESA" ,
                        "MEJOR_EFECTO" ,
                        "MEJOR_GESTOR" ,
                        "MEJOR_FECHA" ,
                        "JERARQUIA_MEJOR",
                        "ID_PROMESA"
            )
            SELECT		*
            FROM 		"LIQUIDACION";
             """),
        text("""
            UPDATE		data_sinfin.liquidacion
            SET			"GESTOR_PAGO"= CONCAT('Canales_',"ENTIDAD_ID"),
                        "FECHA_GESTION_PAGO"= "PAYMENT_DATE",
                        "EFECTO_GESTION_PAGO"= 'Canales'
            WHERE		"GESTOR_PAGO" IS NULL;
             """),
        text("""
            UPDATE 		data_sinfin.promesas AS A
            SET			"ESTADO_PROMESA" = 'CUMPLIDA'
            FROM		data_sinfin.liquidacion AS B
            WHERE		A."ID_PROMESA" = B."ID_PROMESA";
             """),
        text("""
            DROP TABLE "LIQUIDACION";
             """),
        text("""
            DROP TABLE "ESTADO_PROMESAS"; 
             """)
    ]
    return querys
    
    
def modeling_payments(date_query):
    table_payments=(
        'public.tbpagos_consolidado_bogota',
        'public.tbpagos_offshoring',
     )
    query={}
    for table in table_payments:
        read_payments="""
        SELECT		"ID_PAGO",
                    "BATCH_ID",
                    "ENTIDAD_ID",
                    "IDENTIFICACION",
                    "date_entered",
                    "ACCOUNT_NUMBER",
                    "PRODUCT_ID",
                    "PAYMENT_DATE",
                    "PAYMENT_AMOUNT"
        FROM		{}
        WHERE       DATE("date_entered") = '{}'
        """.format(table, date_query)
        query[table]=read_payments
    return query


def read_obligations(date_query):
    table_oblgaciones_sinfin=(
        'public.tbobligacion_consolidado_bogota',
        'public.tbobligacion_offshoring'
    )
    
    query_sinfin={}
    
    
    for table in table_oblgaciones_sinfin:
        read_obligaciones_sinfin="""
        SELECT 
                "ID_OBLIG", 
                "BATCH_ID", 
                "ENTIDAD_ID", 
                "IDENTIFICACION", 
                date_entered, 
                "CUSTOMER_ID", 
                "ACC_CUSTOMER_ID", 
                "PRODUCT_ID", 
                "ACCOUNT_NUMBER", 
                "TEXT1", 
                "TEXT2", 
                "TEXT3", 
                "TEXT4", 
                "TEXT5", 
                "TEXT6", 
                "TEXT7", 
                "TEXT8", 
                "TEXT9", 
                "TEXT10", 
                "TEXT11", 
                "TEXT12", 
                "TEXT13", 
                "TEXT14", 
                "TEXT15", 
                "TEXT16", 
                "TEXT17", 
                "TEXT18", 
                "TEXT19", 
                "TEXT20", 
                "MONEY1", 
                "MONEY2", 
                "MONEY3", 
                "MONEY4", 
                "MONEY5", 
                "MONEY6", 
                "MONEY7", 
                "MONEY8", 
                "MONEY9", 
                "MONEY10", 
                "MONEY11", 
                "MONEY12", 
                "MONEY13", 
                "MONEY14", 
                "MONEY15", 
                "MONEY16", 
                "MONEY17", 
                "MONEY18", 
                "MONEY19", 
                "MONEY20", 
                "NUMBER1", 
                "NUMBER2", 
                "NUMBER3", 
                "NUMBER4", 
                "NUMBER5", 
                "PERCENT1", 
                "PERCENT2", 
                "PERCENT3", 
                "DATE1", 
                "DATE2", 
                "DATE3", 
                "DATE4", 
                "DATE5", 
                "DATE6", 
                "DATE7"
        FROM    {}
        WHERE   "ACCOUNT_NUMBER" IS NOT NULL AND DATE("date_entered") = '{}';
        """.format(table, date_query)

        query_sinfin[table]=read_obligaciones_sinfin
    
    read_obligaciones_local="""SELECT 
                "ID_OBLIG", 
                "BATCH_ID", 
                "ENTIDAD_ID", 
                "IDENTIFICACION", 
                date_entered, 
                "CUSTOMER_ID", 
                "ACC_CUSTOMER_ID", 
                "PRODUCT_ID", 
                "ACCOUNT_NUMBER", 
                "TEXT1", 
                "TEXT2", 
                "TEXT3", 
                "TEXT4", 
                "TEXT5", 
                "TEXT6", 
                "TEXT7", 
                "TEXT8", 
                "TEXT9", 
                "TEXT10", 
                "TEXT11", 
                "TEXT12", 
                "TEXT13", 
                "TEXT14", 
                "TEXT15", 
                "TEXT16", 
                "TEXT17", 
                "TEXT18", 
                "TEXT19", 
                "TEXT20", 
                "MONEY1", 
                "MONEY2", 
                "MONEY3", 
                "MONEY4", 
                "MONEY5", 
                "MONEY6", 
                "MONEY7", 
                "MONEY8", 
                "MONEY9", 
                "MONEY10", 
                "MONEY11", 
                "MONEY12", 
                "MONEY13", 
                "MONEY14", 
                "MONEY15", 
                "MONEY16", 
                "MONEY17", 
                "MONEY18", 
                "MONEY19", 
                "MONEY20", 
                "NUMBER1", 
                "NUMBER2", 
                "NUMBER3", 
                "NUMBER4", 
                "NUMBER5", 
                "PERCENT1", 
                "PERCENT2", 
                "PERCENT3", 
                "DATE1", 
                "DATE2", 
                "DATE3", 
                "DATE4", 
                "DATE5", 
                "DATE6", 
                "DATE7"
        FROM    "data_sinfin".obligaciones
        WHERE   "ACCOUNT_NUMBER" IS NOT NULL   ;""" 

    
    query_local = read_obligaciones_local
    
    return query_sinfin, query_local


def read_nomina():
    text_query = """
    SELECT      *
    FROM        data_sinfin.nomina
    """
    
    return text_query


def update_entidad_booking():
    text_query = """
        UPDATE 	data_sinfin.gestion
        SET		"ENTIDAD_ID" = 'BOOKING'
        WHERE	"ENTIDAD_ID" = 'Booking'
    """
    
    return text_query


def read_gestion_grover(date_init, date_end):
    text = """
        SELECT      A."ACCOUNT_NUMBER",
                    A."ID_EFECTO",
                    A."OBSERVACION",
                    A."HISTORY_DATE",
                    B."JERARQUIA"
        FROM        data_sinfin.gestion AS A
        INNER JOIN  data_sinfin.tipo_contacto AS B ON A."ID_EFECTO" = B."ID_EFECTO"
        WHERE       "ENTIDAD_ID" = 'GROVER' AND DATE("HISTORY_DATE") BETWEEN   '{}' AND  '{}'
    """.format(date_init, date_end)
    return text
    
    
def read_obligations_grover():
    text_query="""
        select		*
        from		data_sinfin.obligaciones
        where		"ENTIDAD_ID" = 'GROVER'
    """
    return text_query

def read_obligations_entidad(table, entidad):
    text = """
        select		"ACCOUNT_NUMBER",
                    "ENTIDAD_ID"
        from		data_sinfin.{}
        where		"ENTIDAD_ID" = '{}'
    """.format(table, entidad)
    
    return text



def definitin_date_read():
    text="""
        select  	date("HISTORY_DATE") as "HISTORY_DATE"
        FROM    	data_sinfin.gestion
        WHERE   	DATE("HISTORY_DATE") >= '2024/09/01' 
        GROUP BY 	"HISTORY_DATE"
        ORDER BY 	DATE("HISTORY_DATE") desc
        LIMIT 1
    """
    
    return text
    
    
def followUp_cases():
    text = """
        SELECT		"GESTOR_ID",
                    D.nombre,
                    d.sucursal,
                    "ENTIDAD_ID",
                    "ACCOUNT_NUMBER",
                    "TELEPHONE",
                    DATE("HISTORY_DATE") AS "FECHA LLAMADA",
                    A."ID_EFECTO",
                    "NEXT_ACTIVITY_DATE",
                    "OBSERVACION",
                    "TIPO_CONTACTO"
        FROM		data_sinfin.gestion AS A
        INNER JOIN	data_sinfin.tipo_contacto AS B ON A."ID_EFECTO" = B."ID_EFECTO"
        INNER JOIN	data_sinfin.user_sinfin AS C ON A."GESTOR_ID" = "loguin"
        INNER JOIN	data_sinfin.nomina AS D ON C.identificacion = d.identificacion
        WHERE		"ENTIDAD_ID" IN ('NATURGY', 'GROVER', 'PNItalia') AND "GESTOR_ID" <> 'maquina' AND "TIPO_CONTACTO" = 'UTIL POSITIVO'  AND DATE ("HISTORY_DATE" ) >= '2024/11/22'
        ORDER BY	"ENTIDAD_ID" ASC, "GESTOR_ID" ASC, "HISTORY_DATE" ASC, "NEXT_ACTIVITY_DATE" DESC
    """
    return text

def query_pay_db():
    text = """
        SELECT      *
        FROM         data_sinfin.pagos
    """
    return text


def query_nomina():
    text = """
        SELECT      *
        FROM         data_sinfin.nomina
    """
    return text

def query_gestion_day():
    text = """
        SELECT      
                    "ACCOUNT_NUMBER",
                    "GESTOR_ID",
                    DATE("HISTORY_DATE") AS "FECHA",
                    EXTRACT(EPOCH FROM ("HISTORY_DATE_END" - "HISTORY_DATE")/60) AS "AHT",
                    EXTRACT(HOUR FROM "HISTORY_DATE") AS "HORA",
                    "ID_EFECTO"
        FROM        data_sinfin.gestion
        WHERE		DATE("HISTORY_DATE") = '2025/01/20' AND "ENTIDAD_ID" in ('NATURGY', 'PNItalia', 'GROVER', 'ASCENDANCY')
    """
    return text

def read_gestion_bbva(date):
    text = """
        SELECT		B."TIPO_CONTACTO",
                    B."JERARQUIA",
                    "ACCOUNT_NUMBER",
                    "IDENTIFICACION",
                    "GESTOR_ID",
                    "HISTORY_DATE",
                    "HISTORY_DATE_END",
                    A."ID_ACCION",
                    A."ID_EFECTO",
                    "OBSERVACION",
                    "NEXT_ACTIVITY_DATE",
                    "TELEPHONE"
        FROM		DATA_SINFIN.GESTION AS A
        INNER JOIN	DATA_SINFIN.TIPO_CONTACTO AS B ON A."ID_EFECTO" = B."ID_EFECTO"
        WHERE		"ENTIDAD_ID" = 'BANCOBBVA' AND DATE("HISTORY_DATE") >= '{}'
        ORDER BY	"ACCOUNT_NUMBER" DESC, "JERARQUIA" ASC
    """.format(date)
    return text