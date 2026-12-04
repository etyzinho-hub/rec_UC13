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

class SaldoInsuficiente(Exception):
    """Cancelamento maior que o total de ingressos vendidos."""

    def __init__(self, vendidos: int):
        super().__init__(f"Saldo insuficiente: apenas {vendidos} ingressos vendidos")
        self.vendidos = vendidos

class CapacidadeInsuficiente(Exception):
    """Nova capacidade menor que o total de ingressos já vendidos."""

    def __init__(self, vendidos: int):
        super().__init__(f"Capacidade menor que os {vendidos} ingressos vendidos")
        self.vendidos = vendidos

class EventoComVendas(Exception):
    """Evento com ingressos vendidos não pode ser excluído."""

    def __init__(self, vendidos: int):
        super().__init__(f"Evento possui {vendidos} ingressos vendidos")
        self.vendidos = vendidos    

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

def registrar_ingressos(evento_id: int, quantidade: int):

    conexao = conectar()
    try:
        with conexao:   
            cursor = conexao.execute(
                """UPDATE eventos
                   SET ingressos_vendidos = ingressos_vendidos + ?
                   WHERE id = ? AND ingressos_vendidos + ? <= capacidade""",
                (quantidade, evento_id, quantidade),
            )
            
        
            linha = conexao.execute(
                "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
                (evento_id,),
            ).fetchone()

        if linha is None:
            raise EventoNaoEncontrado(evento_id)
            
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
        with conexao:  
            cursor = conexao.execute(
                """UPDATE eventos
                      SET ingressos_vendidos = ingressos_vendidos - ?
                    WHERE id = ? AND ingressos_vendidos - ? >= 0""",
                (quantidade, evento_id, quantidade),
            )
            linha = conexao.execute(
                "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
                (evento_id,),
            ).fetchone()
        if linha is None:
            raise EventoNaoEncontrado(evento_id)
        if cursor.rowcount == 0:
            raise SaldoInsuficiente(linha["ingressos_vendidos"])
        return dict(linha)
    finally:
        conexao.close()

def atualizar_evento(evento_id: int, nome: str, capacidade: int):
    conexao = conectar()
    try:
        with conexao:
            cursor = conexao.execute(
                """UPDATE eventos
                      SET nome = ?, capacidade = ?
                    WHERE id = ? AND ingressos_vendidos <= ?""",
                (nome, capacidade, evento_id, capacidade),
            )
            linha = conexao.execute(
                "SELECT id, nome, capacidade, ingressos_vendidos FROM eventos WHERE id = ?",
                (evento_id,),
            ).fetchone()
        if linha is None:
            raise EventoNaoEncontrado(evento_id)
        if cursor.rowcount == 0:
            raise CapacidadeInsuficiente(linha["ingressos_vendidos"])
        return dict(linha)
    finally:
        conexao.close()

def excluir_evento(evento_id: int):
    conexao = conectar()
    try:
        with conexao:
            cursor = conexao.execute(
                "DELETE FROM eventos WHERE id = ? AND ingressos_vendidos = 0",
                (evento_id,),
            )
            linha = conexao.execute(
                "SELECT ingressos_vendidos FROM eventos WHERE id = ?",
                (evento_id,),
            ).fetchone()
        if cursor.rowcount == 1:
            return  # excluído
        if linha is None:
            raise EventoNaoEncontrado(evento_id)
        raise EventoComVendas(linha["ingressos_vendidos"])
    finally:
        conexao.close()