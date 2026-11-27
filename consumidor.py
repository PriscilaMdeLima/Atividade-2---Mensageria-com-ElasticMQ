"""Consumidor: retira mensagens da fila 'guias', processa e SÓ ENTÃO apaga.

Base: código do enunciado da Atividade individual 2. Diferenças pequenas e declaradas:
  - processar() espera um instante (PROCESSAR_ATRASO, padrão 0,5 s) para simular o trabalho de
    gerar a guia; sem isso um consumidor esvazia a fila tão rápido que a divisão entre dois
    consumidores quase não aparece. Use PROCESSAR_ATRASO=0 para desligar.
  - print(..., flush=True) para a saída aparecer na hora, mesmo quando redirecionada.
"""
import json
import os
import time

import boto3

ATRASO = float(os.environ.get("PROCESSAR_ATRASO", "0.5"))

sqs = boto3.client(
    "sqs", endpoint_url="http://localhost:9324", region_name="us-east-1",
    aws_access_key_id="x", aws_secret_access_key="x")
url = sqs.get_queue_url(QueueName="guias")["QueueUrl"]


def processar(pedido):
    if "requisicaoId" not in pedido:
        raise ValueError("mensagem sem requisicaoId")
    time.sleep(ATRASO)  # simula o trabalho de gerar a guia
    print(os.getpid(), "guia G-" + pedido["requisicaoId"], pedido.get("hospital"), flush=True)


print(os.getpid(), "consumidor no ar, aguardando mensagens...", flush=True)
while True:
    resp = sqs.receive_message(
        QueueUrl=url, MaxNumberOfMessages=10, WaitTimeSeconds=10,
        MessageSystemAttributeNames=["ApproximateReceiveCount"])
    for m in resp.get("Messages", []):
        try:
            processar(json.loads(m["Body"]))
            # só depois de processar com sucesso a mensagem é apagada da fila
            sqs.delete_message(QueueUrl=url, ReceiptHandle=m["ReceiptHandle"])
        except Exception as e:
            # sem delete_message: a mensagem volta à fila após o visibility timeout
            print("falhou; volta para a fila:", e, m.get("Attributes"), flush=True)
