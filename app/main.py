"""API de eventos — projeto recebido para manutenção."""
from fastapi import FastAPI, HTTPException, Response, status
from . import repositorio
from .schemas import EventoEntrada, PedidoIngressos

app = FastAPI(title="API de Eventos — UC-13", version="0.2")

@app.get("/api/saude")
def saude():
    return {"status": "ok", "servico": "eventos"}

@app.get("/api/eventos")
def listar():
    return repositorio.listar_eventos() 

@app.get("/api/eventos/{evento_id}")
def consultar(evento_id: int):
    evento = repositorio.buscar_evento(evento_id)
    if evento is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return evento

@app.post("/api/eventos", status_code=status.HTTP_201_CREATED)
def cadastrar(dados: EventoEntrada):
    evento_id = repositorio.criar_evento(dados.nome, dados.capacidade)
    return {"id": evento_id, "nome": dados.nome, "capacidade": dados.capacidade,
            "ingressos_vendidos": 0}

@app.put("/api/eventos/{evento_id}")
def atualizar(evento_id: int, dados: EventoEntrada):
    try:
        return repositorio.atualizar_evento(evento_id, dados.nome, dados.capacidade)
    except repositorio.EventoNaoEncontrado:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    except repositorio.CapacidadeInsuficiente as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Capacidade não pode ser menor que os {erro.vendidos} "
                   f"ingressos já vendidos",
        )

@app.delete("/api/eventos/{evento_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(evento_id: int):
    try:
        repositorio.excluir_evento(evento_id)
    except repositorio.EventoNaoEncontrado:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    except repositorio.EventoComVendas as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Evento possui {erro.vendidos} ingressos vendidos e não pode ser excluído",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.post("/api/eventos/{evento_id}/ingressos", status_code=status.HTTP_201_CREATED)
def comprar_ingressos(evento_id: int, pedido: PedidoIngressos):
    try:
        return repositorio.registrar_ingressos(evento_id, pedido.quantidade)
    except repositorio.EventoNaoEncontrado:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    except repositorio.VagasInsuficientes as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Vagas insuficientes: solicitados {pedido.quantidade}, "
                   f"disponíveis {erro.disponiveis}",
        )

@app.get("/api/eventos/{evento_id}/disponibilidade")
def disponibilidade(evento_id: int):
    resultado = repositorio.consultar_disponibilidade(evento_id)
    if resultado is None:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return resultado

@app.get("/api/relatorios/mais-vendidos")
def relatorio_mais_vendidos():
    return repositorio.listar_mais_vendidos()

@app.post("/api/eventos/{evento_id}/cancelamentos")
def cancelar_ingressos(evento_id: int, pedido: PedidoIngressos):
    try:
        return repositorio.cancelar_ingressos(evento_id, pedido.quantidade)
    except repositorio.EventoNaoEncontrado:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    except repositorio.SaldoInsuficiente as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Saldo insuficiente: solicitados {pedido.quantidade} cancelamentos, "
                   f"vendidos {erro.vendidos}",
        )