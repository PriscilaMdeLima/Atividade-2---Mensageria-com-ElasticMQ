"""Cria a fila 'guias' no ElasticMQ com visibility timeout de 15 segundos.

Equivale ao comando do enunciado (sem precisar da AWS CLI nem de variáveis de ambiente):
    aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 \
        --endpoint-url http://localhost:9324

Uso:
    python criar_fila.py            cria a fila (pode rodar mais de uma vez)
    python criar_fila.py --limpar   esvazia a fila (para repetir um experimento do zero)
    python criar_fila.py --dlq      opcional: cria também a fila de mensagens mortas
                                    (a inválida sai da fila após 3 tentativas)
"""
import argparse
import json

import boto3

ENDPOINT = "http://localhost:9324"


def cliente():
    return boto3.client(
        "sqs", endpoint_url=ENDPOINT, region_name="us-east-1",
        aws_access_key_id="x", aws_secret_access_key="x")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limpar", action="store_true", help="esvazia a fila guias")
    ap.add_argument("--dlq", action="store_true", help="cria a DLQ guias-dlq (maxReceiveCount=3)")
    args = ap.parse_args()

    sqs = cliente()
    try:
        url = sqs.create_queue(QueueName="guias", Attributes={"VisibilityTimeout": "15"})["QueueUrl"]
    except Exception as e:
        print("Não consegui falar com o ElasticMQ em", ENDPOINT)
        print("Ele está rodando? (docker run --rm -p 9324:9324 softwaremill/elasticmq-native)")
        print("Detalhe:", e)
        raise SystemExit(1)

    if args.limpar:
        sqs.purge_queue(QueueUrl=url)
        print("Fila esvaziada.")

    if args.dlq:
        dlq_url = sqs.create_queue(QueueName="guias-dlq")["QueueUrl"]
        arn = sqs.get_queue_attributes(QueueUrl=dlq_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
        sqs.set_queue_attributes(QueueUrl=url, Attributes={
            "RedrivePolicy": json.dumps({"deadLetterTargetArn": arn, "maxReceiveCount": "3"})})
        print("DLQ configurada:", dlq_url, "(maxReceiveCount = 3)")

    attrs = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["All"])["Attributes"]
    print("QueueUrl:", url)
    print("VisibilityTimeout:", attrs.get("VisibilityTimeout"), "segundos")


if __name__ == "__main__":
    main()
