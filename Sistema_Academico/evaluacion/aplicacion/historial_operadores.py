"""Resuelve los nombres de usuario que se muestran en los historiales de Evaluación."""
from identidad_acceso.api import IConsultaUsuarios


def historial_con_operadores(filas, usuarios: IConsultaUsuarios):
    if not filas:
        return []

    ids = tuple(dict.fromkeys(fila['usuario_id'] for fila in filas))
    usernames = usuarios.usernames_por_id(ids)
    historial = []
    for fila in filas:
        entrada = dict(fila)
        usuario_id = entrada.pop('usuario_id')
        # El historial solo incluye entradas asociadas a una cuenta existente.
        if usuario_id in usernames:
            entrada['usuario'] = usernames[usuario_id]
            historial.append(entrada)
    return historial
