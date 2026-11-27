"""Demonstração automática para o vídeo: fila no ar, dois consumidores e a mensagem inválida voltando.

Pré-requisito: o ElasticMQ já está rodando (docker run --rm -p 9324:9324 softwaremill/elasticmq-native).
Uso (ambiente virtual ativo, dentro da pasta do projeto):
    1. Troque AUTOR abaixo pelo seu nome.
    2. Aumente a fonte do terminal e comece a gravar a tela.
    3. python demo_video.py
    4. Quando aparecer FIM, pare a gravação.
Dura cerca de 1min40. O script esvazia a fila, sobe 2 consumidores, roda o produtor, mostra a
saída dos dois com rótulos [C1] e [C2] e fecha com um resumo. Só usa a biblioteca padrão e o boto3.
"""
import os
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import boto3

AUTOR = "PRISCILA MACIEL DE LIMA"  # <-- troque pelo seu nome
ENDPOINT = "http://localhost:9324"
RAIZ = Path(__file__).resolve().parent
FATOR = float(os.environ.get("DEMO_PAUSA", "1"))
try:
    sys.stdout.reconfigure(errors="replace")
except Exception:
    pass


def pausa(s):
    time.sleep(s * FATOR)


def limpar():
    if sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")
    else:
        print("\n\n")


def legenda(titulo, *linhas, segundos=4):
    limpar()
    print("=" * 70)
    print(f" {titulo}")
    for l in linhas:
        print(f" {l}")
    print("=" * 70)
    print()
    pausa(segundos)


def cliente():
    return boto3.client("sqs", endpoint_url=ENDPOINT, region_name="us-east-1",
                        aws_access_key_id="x", aws_secret_access_key="x")


fila = queue.Queue()
eventos = []  # (instante, indice_do_consumidor, linha)
procs = []


def leitor(idx, proc):
    for linha in proc.stdout:
        fila.put((idx, linha.rstrip()))


def iniciar_consumidor(idx):
    env = dict(os.environ, PYTHONUNBUFFERED="1")
    p = subprocess.Popen([sys.executable, "-u", "consumidor.py"], cwd=RAIZ, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    threading.Thread(target=leitor, args=(idx, p), daemon=True).start()
    procs.append(p)
    return p


def drena(segundos, ate=None):
    """Mostra a saída dos consumidores por 'segundos'; para antes se ate() ficar verdadeiro."""
    fim = time.time() + segundos
    while time.time() < fim:
        try:
            idx, linha = fila.get(timeout=0.3)
        except queue.Empty:
            if ate and ate():
                return
            continue
        eventos.append((time.time(), idx, linha))
        print(f"[C{idx}] {linha}", flush=True)
        if ate and ate():
            return


def falhas():
    return sum(1 for _, _, l in eventos if "falhou" in l)


def resumo():
    guias = [(i, re.search(r"guia G-(R-\d+)", l).group(1)) for _, i, l in eventos if re.search(r"guia G-R-\d+", l)]
    por = {1: [], 2: []}
    for i, g in guias:
        por[i].append(g)
    ordem = [g for _, g in guias]
    contagens = [m.group(1) for _, _, l in eventos for m in [re.search(r"ApproximateReceiveCount'?\"?: '?\"?(\d+)", l)] if m]
    print(f"Guias geradas: {len(guias)} de 20 pedidos válidos")
    print(f"  Consumidor 1: {len(por[1])} guias | Consumidor 2: {len(por[2])} guias")
    print(f"  C1: {', '.join(por[1][:6])}{' ...' if len(por[1]) > 6 else ''}")
    print(f"  C2: {', '.join(por[2][:6])}{' ...' if len(por[2]) > 6 else ''}")
    print(f"Ordem global mantida? {'SIM' if ordem == sorted(ordem) else 'NÃO'} (a fila padrão não garante ordem)")
    print(f"Mensagem inválida: falhou {falhas()} vez(es); ApproximateReceiveCount visto: {', '.join(contagens) or '-'}")
    print("  -> ela reaparece a cada 15 s (visibility timeout) porque nunca é apagada.")


def main():
    legenda("MENSAGERIA - FILA COMPATIVEL COM SQS (ElasticMQ)",
            "Atividade individual 2 - Infraestrutura de Software",
            f"Autor: {AUTOR}", "",
            "Produtor -> fila 'guias' -> consumidores -> guia de transporte",
            "Caminho A: ElasticMQ local (Docker), mesma API do Amazon SQS", segundos=6)

    legenda("PASSO 1 - Fila no ar", "Criando/verificando a fila 'guias' (VisibilityTimeout = 15 s)", segundos=2)
    try:
        sqs = cliente()
        url = sqs.create_queue(QueueName="guias", Attributes={"VisibilityTimeout": "15"})["QueueUrl"]
        attrs = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["All"])["Attributes"]
    except Exception as e:
        print("ERRO: não consegui falar com o ElasticMQ em", ENDPOINT)
        print("Suba antes:  docker run --rm -p 9324:9324 softwaremill/elasticmq-native")
        print("Detalhe:", e)
        sys.exit(1)
    print("QueueUrl:", url)
    print("VisibilityTimeout:", attrs.get("VisibilityTimeout"), "segundos")
    try:
        sqs.purge_queue(QueueUrl=url)
        print("Fila esvaziada para começar do zero.")
    except Exception:
        pass
    pausa(6)

    legenda("PASSO 2 - Dois consumidores no ar",
            "Cada um mostra o seu PID e rotula a saída: [C1] e [C2]", segundos=3)
    for i in (1, 2):
        iniciar_consumidor(i)
    drena(4)
    pausa(2)

    legenda("PASSO 3 - O produtor publica 21 mensagens",
            "20 pedidos válidos (R-001 a R-020) + 1 inválido (sem requisicaoId)", segundos=3)
    r = subprocess.run([sys.executable, "produtor.py"], cwd=RAIZ, capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())
    print()
    pausa(2)

    legenda("PASSO 4 - Os consumidores dividem o trabalho",
            "Mensagem válida: processa e depois apaga (delete_message)",
            "Mensagem inválida: falha, NÃO é apagada e volta a cada 15 s (visibility timeout)", segundos=5)
    drena(75, ate=lambda: falhas() >= 3)
    drena(2)
    pausa(3)

    legenda("PASSO 5 - Resumo do que aconteceu", segundos=2)
    resumo()
    pausa(14)

    for p in procs:
        p.terminate()
    legenda("FIM",
            "Fila no ar, dois consumidores dividindo o trabalho e a inválida voltando.",
            "Respostas, decisões e Uso de IA: veja o README do repositório.",
            f"Autor: {AUTOR}", segundos=6)


if __name__ == "__main__":
    try:
        main()
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
