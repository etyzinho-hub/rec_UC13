"""Operações da API sobre o arquivo SQLite do projeto."""
import os
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CAMINHO_BANCO = Path(os.environ.get(
    "UC13_DB_PATH", str(RAIZ / "dados" / "eventos.db")
))

# --- EXCEÇÕES PERSONALIZADAS ---
class EventoNaoEncontrado(LookupError):
    pass

class VagasInsuficientes(Exception):
    def __init__(self, disponiveis: int):
        super().__init__(f"Vagas insuficientes: restam {disponiveis}")
        self.disponiveis = disponiveis

# --- CONEXÃO ---
def conectar():
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao

# --- OPERAÇÕES DE EVENTOS ---
def listar_eventos():
    conexao = conectar()
    try:
        linhas = conexao.execute(
            """SELECT id, nome, capacidade, ingressos_vendidos
               FROM eventos
               ORDER BY id"""
        ).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conexao.close()

def buscar_evento(evento_id: int):
    conexao = conectar()
    try:
        linha = conexao.execute(
            "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
            (evento_id,),
        ).fetchone()
        return dict(linha) if linha is not None else None
    finally:
        conexao.close()

def criar_evento(nome: str, capacidade: int):
    conexao = conectar()
    try:
        cursor = conexao.execute(
            "INSERT INTO eventos (nome, capacidade, ingressos_vendidos) VALUES (?, ?, 0)",
            (nome, capacidade),
        )
        conexao.commit()
        return cursor.lastrowid
    finally:
        conexao.close()

# --- REGRA DE NEGÓCIO CORRIGIDA ---
def registrar_ingressos(evento_id: int, quantidade: int):

    conexao = conectar()
    try:
        with conexao:   # Abre transação: commit se der certo, rollback se der erro
            # O WHERE impede que a soma ultrapasse a capacidade
            cursor = conexao.execute(
                """UPDATE eventos
                   SET ingressos_vendidos = ingressos_vendidos + ?
                   WHERE id = ? AND ingressos_vendidos + ? <= capacidade""",
                (quantidade, evento_id, quantidade),
            )
            
            # Busca a linha para saber se o evento existe ou para retornar os dados atualizados
            linha = conexao.execute(
                "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
                (evento_id,),
            ).fetchone()

        # Se a linha não existir, o evento não foi encontrado (404)
        if linha is None:
            raise EventoNaoEncontrado(evento_id)
            
        # Se rowcount for 0, significa que a condição do WHERE falhou (409)
        if cursor.rowcount == 0:
            raise VagasInsuficientes(linha["capacidade"] - linha["ingressos_vendidos"])
            
        return dict(linha)
    finally:
        conexao.close()

# --- OUTRAS OPERAÇÕES ---
def consultar_disponibilidade(evento_id: int):
    evento = buscar_evento(evento_id)
    if evento is None:
        return None
    return {
        "evento_id": evento["id"],  
        "nome": evento["nome"],
        "capacidade": evento["capacidade"],
        "ingressos_vendidos": evento["ingressos_vendidos"],
        "vagas_disponiveis": evento["capacidade"] - evento["ingressos_vendidos"],
    }

def listar_mais_vendidos(limite: int = 3):
    conexao = conectar()
    try:
        # NOTA: Corrigido de ASC para DESC, pois "mais vendidos" deve ser do maior para o menor.
        linhas = conexao.execute(
            """SELECT id, nome, capacidade, ingressos_vendidos
               FROM eventos
               ORDER BY ingressos_vendidos DESC, id ASC
               LIMIT ?""",
            (limite,),
        ).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conexao.close()

def cancelar_ingressos(evento_id: int, quantidade: int):
    conexao = conectar()
    try:
        cursor = conexao.execute(
            """UPDATE eventos
               SET ingressos_vendidos = ingressos_vendidos - ?
               WHERE id = ?""",
            (quantidade, evento_id),
        )
        if cursor.rowcount == 0:
            return None
        conexao.commit()
        linha = conexao.execute(
            """SELECT id, nome, capacidade, ingressos_vendidos
               FROM eventos WHERE id = ?""",
            (evento_id,),
        ).fetchone()
        return dict(linha)
    finally:
        conexao.close()