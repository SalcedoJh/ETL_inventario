import os
import re
import unicodedata
import pandas as pd

CARPETA_ACTUAL = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_ENTRADA = os.path.join(CARPETA_ACTUAL, "datos_inventario_sucio.csv")

COLUMNAS_REQUERIDAS = [
    "sku", "fecha_ingreso", "categoria", "producto",
    "stock", "costo_unitario", "proveedor", "estado",
]

MAPA_CATEGORIAS = {
    "tech": "tecnologia",
    "tecnologia": "tecnologia",
    "electronica": "tecnologia",
    "home": "hogar",
    "hogar": "hogar",
    "ropa": "moda",
    "moda": "moda",
    "food": "alimentos",
    "alimentos": "alimentos",
}

MAPA_ESTADOS = {
    "activo": "activo",
    "activa": "activo",
    "inactivo": "inactivo",
    "inactiva": "inactivo",
    "descontinuado": "descontinuado",
    "descontinuada": "descontinuado",
}
def quitar_tildes(texto: str) -> str:
    texto_normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(letra for letra in texto_normalizado if not unicodedata.combining(letra))


def normalizar_texto_clave(texto) -> str:
    if pd.isna(texto):
        return ""
    texto = str(texto).strip().lower()
    texto = quitar_tildes(texto)
    return texto


def normalizar_texto_visible(texto) -> str:
    if pd.isna(texto):
        return ""
    return re.sub(r"\s+", " ", str(texto).strip())

def extraer_datos(ruta_csv: str) -> pd.DataFrame:
    if not os.path.exists(ruta_csv):
        raise FileNotFoundError(f"No se encontró el archivo: {ruta_csv}")

    df = pd.read_csv(ruta_csv, sep=";", dtype=str, keep_default_na=False)

    columnas_faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]
    if columnas_faltantes:
        raise ValueError(
            f"Faltan columnas requeridas en el archivo: {columnas_faltantes}"
        )

    return df


def convertir_fecha(valor: str):
    valor = str(valor).strip()
    formatos_posibles = ["%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"]
    for formato in formatos_posibles:
        fecha = pd.to_datetime(valor, format=formato, errors="coerce")
        if pd.notna(fecha):
            return fecha
    return pd.NaT

def convertir_costo(valor: str):
    if valor is None:
        return float("nan")
    texto = str(valor).strip()
    texto = texto.replace("S/", "").replace("s/", "").strip()
    texto = texto.replace(" ", "")

    if texto == "":
        return float("nan")

    if "," in texto and "." not in texto:
        texto = texto.replace(",", ".")
    else:
        texto = texto.replace(",", "")

    try:
        return float(texto)
    except ValueError:
        return float("nan")

def convertir_stock(valor: str):
    texto = str(valor).strip()
    try:
        return int(float(texto))
    except ValueError:
        return float("nan")

def transformar_datos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sku_original"] = df["sku"]
    df["fecha_ingreso_original"] = df["fecha_ingreso"]
    df["categoria_original"] = df["categoria"]
    df["stock_original"] = df["stock"]
    df["costo_unitario_original"] = df["costo_unitario"]
    df["proveedor_original"] = df["proveedor"]
    df["estado_original"] = df["estado"]

    df["sku"] = df["sku"].apply(normalizar_texto_visible)
    df["producto"] = df["producto"].apply(normalizar_texto_visible)
    df["proveedor"] = df["proveedor"].apply(normalizar_texto_visible)

    categoria_clave = df["categoria"].apply(normalizar_texto_clave)
    df["categoria"] = categoria_clave.map(MAPA_CATEGORIAS)

    estado_clave = df["estado"].apply(normalizar_texto_clave)
    df["estado"] = estado_clave.map(MAPA_ESTADOS)

    df["fecha_ingreso_limpia"] = df["fecha_ingreso"].apply(convertir_fecha)

    df["stock"] = df["stock"].apply(convertir_stock)
    df["costo_unitario"] = df["costo_unitario"].apply(convertir_costo)

    df["anio_mes"] = df["fecha_ingreso_limpia"].dt.strftime("%Y-%m")

    df["valor_inventario"] = df["stock"] * df["costo_unitario"]

    return df

def validar_datos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    motivos = pd.Series([[] for _ in range(len(df))], index=df.index)

    def agregar_motivo(condicion, texto_motivo):
        for fila in df.index[condicion]:
            motivos[fila].append(texto_motivo)

    agregar_motivo(df["sku"].eq(""), "sku vacio")
    agregar_motivo(df["fecha_ingreso_limpia"].isna(), "fecha_ingreso invalida")
    agregar_motivo(df["stock"].isna(), "stock vacio o no numerico")
    agregar_motivo(df["stock"].notna() & (df["stock"] < 0), "stock menor a cero")
    agregar_motivo(df["costo_unitario"].isna(), "costo_unitario vacio o no numerico")
    agregar_motivo(
        df["costo_unitario"].notna() & (df["costo_unitario"] <= 0),
        "costo_unitario menor o igual a cero",
    )
    agregar_motivo(df["categoria"].isna(), "categoria no reconocida")
    agregar_motivo(df["proveedor"].eq(""), "proveedor vacio")
    agregar_motivo(df["estado"].isna(), "estado no reconocido")

    df["motivo_rechazo"] = motivos.apply(lambda lista: "; ".join(lista))
    return df

def construir_salida_limpios(df_validos: pd.DataFrame) -> pd.DataFrame:
    columnas = [
        "sku", "fecha_ingreso_limpia", "anio_mes", "categoria", "producto",
        "stock", "costo_unitario", "valor_inventario", "proveedor", "estado",
    ]
    salida = df_validos[columnas].copy()
    salida["fecha_ingreso_limpia"] = salida["fecha_ingreso_limpia"].dt.strftime("%Y-%m-%d")
    salida["stock"] = salida["stock"].astype(int)
    salida["costo_unitario"] = salida["costo_unitario"].round(2)
    salida["valor_inventario"] = salida["valor_inventario"].round(2)
    return salida

def construir_resumen_inventario(df_limpios: pd.DataFrame) -> pd.DataFrame:
    resumen = (
        df_limpios.groupby("categoria")
        .agg(
            productos_validos=("sku", "count"),
            stock_total=("stock", "sum"),
            valor_inventario_total=("valor_inventario", "sum"),
            costo_promedio=("costo_unitario", "mean"),
        )
        .reset_index() 
    )
    resumen["valor_inventario_total"] = resumen["valor_inventario_total"].round(2)
    resumen["costo_promedio"] = resumen["costo_promedio"].round(2)
    return resumen

def construir_salida_rechazados(df_rechazados: pd.DataFrame) -> pd.DataFrame:
    columnas_originales = {
        "sku_original": "sku",
        "fecha_ingreso_original": "fecha_ingreso",
        "categoria_original": "categoria",
        "producto": "producto",
        "stock_original": "stock",
        "costo_unitario_original": "costo_unitario",
        "proveedor_original": "proveedor",
        "estado_original": "estado",
        "motivo_rechazo": "motivo_rechazo",
    }
    salida = df_rechazados[list(columnas_originales.keys())].copy()
    salida = salida.rename(columns=columnas_originales)
    return salida


def construir_calidad_datos(
    total_original: int,
    duplicados_eliminados: int,
    registros_post_duplicados: int,
    registros_limpios: int,
    registros_rechazados: int,
) -> pd.DataFrame:

    if registros_post_duplicados > 0:
        porcentaje_rechazados = round(
            (registros_rechazados / registros_post_duplicados) * 100, 2
        )
    else:
        porcentaje_rechazados = 0.0  

    return pd.DataFrame([{
        "total_registros_originales": total_original,
        "duplicados_eliminados": duplicados_eliminados,
        "registros_post_duplicados": registros_post_duplicados,
        "registros_limpios": registros_limpios,
        "registros_rechazados": registros_rechazados,
        "porcentaje_rechazados": porcentaje_rechazados,
    }])


def exportar_resultados(df_limpios, df_resumen, df_rechazados, df_calidad):
    df_limpios.to_csv(
        os.path.join(CARPETA_ACTUAL, "salida_productos_limpios.csv"),
        sep=";", index=False, encoding="utf-8-sig",
    )
    df_resumen.to_csv(
        os.path.join(CARPETA_ACTUAL, "salida_resumen_inventario.csv"),
        sep=";", index=False, encoding="utf-8-sig",
    )
    df_rechazados.to_csv(
        os.path.join(CARPETA_ACTUAL, "salida_registros_rechazados.csv"),
        sep=";", index=False, encoding="utf-8-sig",
    )
    df_calidad.to_csv(
        os.path.join(CARPETA_ACTUAL, "salida_calidad_datos.csv"),
        sep=";", index=False, encoding="utf-8-sig",
    )


def ejecutar_etl():
    
    df_crudo = extraer_datos(ARCHIVO_ENTRADA)
    total_original = len(df_crudo)

    df_sin_duplicados = df_crudo.drop_duplicates(keep="first").reset_index(drop=True)
    duplicados_eliminados = total_original - len(df_sin_duplicados)
    registros_post_duplicados = len(df_sin_duplicados)

    df_transformado = transformar_datos(df_sin_duplicados)

    df_validado = validar_datos(df_transformado)
    df_validos = df_validado[df_validado["motivo_rechazo"] == ""].copy()
    df_rechazados = df_validado[df_validado["motivo_rechazo"] != ""].copy()

    salida_limpios = construir_salida_limpios(df_validos)
    salida_resumen = construir_resumen_inventario(salida_limpios)
    salida_rechazados = construir_salida_rechazados(df_rechazados)
    salida_calidad = construir_calidad_datos(
        total_original=total_original,
        duplicados_eliminados=duplicados_eliminados,
        registros_post_duplicados=registros_post_duplicados,
        registros_limpios=len(df_validos),
        registros_rechazados=len(df_rechazados),
    )

    exportar_resultados(salida_limpios, salida_resumen, salida_rechazados, salida_calidad)

    print("Proceso ETL finalizado correctamente.")
    print(f"  Registros originales:        {total_original}")
    print(f"  Duplicados eliminados:       {duplicados_eliminados}")
    print(f"  Registros válidos:           {len(df_validos)}")
    print(f"  Registros rechazados:        {len(df_rechazados)}")
    print("Archivos generados:")
    print("  - salida_productos_limpios.csv")
    print("  - salida_resumen_inventario.csv")
    print("  - salida_registros_rechazados.csv")
    print("  - salida_calidad_datos.csv")


if __name__ == "__main__":
    ejecutar_etl()