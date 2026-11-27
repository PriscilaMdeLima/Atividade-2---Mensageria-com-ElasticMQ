# Atividade individual 2 · Mensageria (fila compatível com o Amazon SQS)

**Infraestrutura de Software · ADS · CESAR School · 2026.2**
**Autor:** [PREENCHER: seu nome completo]
**Vídeo (até 3 min):** [PREENCHER: link do vídeo]

## 1. O que foi feito
Uma comunicação assíncrona com fila para o **Rota Vital**: um **produtor** publica pedidos de guia de transporte,
e **consumidores** retiram as mensagens, processam (geram a guia) e só então confirmam (apagam). Foram
demonstradas as quatro ideias da atividade:

1. a mensagem só sai da fila quando o consumidor a **apaga** depois de processar;
2. **vários consumidores dividem** o trabalho;
3. a fila padrão entrega **pelo menos uma vez**;
4. uma falha faz a mensagem **voltar** após o *visibility timeout* (aqui, 15 s).

## 2. Caminho escolhido
**Caminho A: ElasticMQ local em Docker.** É uma fila que implementa a mesma API do Amazon SQS. O código usa o
`boto3` (SDK da AWS); para usar o SQS de verdade bastaria remover o `endpoint_url` e as credenciais falsas.
Não foi usada conta em provedor nem cartão de crédito.

## 3. Como rodar (Windows)
Pré-requisitos: **Docker Desktop** (guia em [`docs/instalar_docker.md`](docs/instalar_docker.md)) e **Python 3.12**.

**Terminal 1: a fila (deixe rodando)**
```
docker run --rm -p 9324:9324 softwaremill/elasticmq-native
```
(ou, com o arquivo da pasta: `docker compose up`)

**Terminal 2: preparar o ambiente e criar a fila**
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python criar_fila.py
```
O `criar_fila.py` cria a fila `guias` com `VisibilityTimeout=15`, o equivalente em Python do comando do enunciado:
`aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 --endpoint-url http://localhost:9324`.
(Se preferir a AWS CLI, no Windows use Git Bash ou WSL, como o enunciado recomenda.)

**Experimento 1: um consumidor**
- Terminal 2: `python consumidor.py`
- Terminal 3 (com o ambiente ativo): `python produtor.py`
- Observe as 20 guias geradas e a mensagem inválida reaparecendo a cada 15 s, com `ApproximateReceiveCount` aumentando.

**Experimento 2: dois consumidores**
- Pare tudo com Ctrl+C e esvazie a fila: `python criar_fila.py --limpar`
- Abra **dois** terminais com `python consumidor.py` (cada um mostra o seu PID) e rode `python produtor.py` de novo.
- Anote como as mensagens se dividiram e se a ordem foi mantida.

**Demonstração automática (usada no vídeo):** com o ElasticMQ no ar, `python demo_video.py` esvazia a fila, sobe
dois consumidores, roda o produtor e mostra a saída dos dois com legendas e um resumo (cerca de 1min40).

**Opcional (DLQ):** `python criar_fila.py --dlq` cria a fila de mensagens mortas e configura `maxReceiveCount=3`.

## 4. Arquivos
```
criar_fila.py     cria/esvazia a fila 'guias' (VisibilityTimeout=15) e, opcionalmente, a DLQ
produtor.py       publica 20 pedidos válidos e 1 inválido
consumidor.py     retira, processa e só então apaga a mensagem
demo_video.py     demonstração automática com 2 consumidores (para o vídeo)
compose.yaml      sobe o ElasticMQ com "docker compose up"
docs/             guia do Docker Desktop, estudo das perguntas, roteiro do vídeo
evidencias/       prints dos comandos e das saídas
```
O `consumidor.py` segue o código do enunciado, com uma diferença declarada: a função `processar()` espera
0,5 s (variável `PROCESSAR_ATRASO`) para simular o trabalho. Sem isso, um consumidor esvazia a fila tão rápido que
a divisão entre dois quase não aparece.

## 5. Evidências
Prints em [`evidencias/`](evidencias/):
- [ ] `01_docker_hello_world.png`: Docker funcionando
- [ ] `02_elasticmq_no_ar.png`: ElasticMQ rodando
- [ ] `03_criar_fila.png`: fila criada com `VisibilityTimeout: 15`
- [ ] `04_um_consumidor.png`: 20 guias geradas por um consumidor
- [ ] `05_invalida_voltando.png`: mensagem inválida reaparecendo com `ApproximateReceiveCount` 1, 2, 3
- [ ] `06_dois_consumidores.png`: dois terminais com PIDs diferentes dividindo as mensagens
- [ ] `07_resumo_demo.png`: resumo final do `demo_video.py`

## 6. Respostas às perguntas
> Responda **com as suas palavras**, com base no que você viu rodar. As dicas abaixo dizem o que cada resposta precisa cobrir;
> o material de estudo está em [`docs/estudo_perguntas.md`](docs/estudo_perguntas.md).

**1. Por que o consumidor só apaga a mensagem depois de processar? O que aconteceria se apagasse antes?**
Cobrir: o que `delete_message` faz; o que acontece se o processamento falhar depois de apagar.
[PREENCHER]

**2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida? O que a documentação do SQS diz sobre ordem nas filas padrão?**
Cobrir: o que você observou (quantas guias para cada PID); a ordem global; o que diz a página de filas padrão do SQS.
[PREENCHER]

**3. A fila padrão garante entrega pelo menos uma vez, e a mesma mensagem pode chegar duas vezes. O que isso exige do consumidor? Como o tornariam idempotente?**
Cobrir: o que é idempotência; uma estratégia concreta (por exemplo, usar o `requisicaoId` para não gerar a mesma guia duas vezes).
[PREENCHER]

**4. Expliquem o visibility timeout com o que viram na mensagem inválida. Para que serve uma DLQ?**
Cobrir: o intervalo de 15 s e o `ApproximateReceiveCount` que você viu; o problema de a inválida voltar para sempre e como a DLQ resolve.
[PREENCHER]

**5. No Rota Vital, qual a diferença entre o hospital chamar a emissão de guia diretamente (síncrono) e passar por uma fila (assíncrono)? O que se ganha e o que se perde?**
Cobrir: pelo menos dois ganhos e duas perdas, com exemplos do Rota Vital.
[PREENCHER]

## 7. Decisões
| Decisão | Alternativas | Justificativa |
|---|---|---|
| ElasticMQ local (Caminho A) | Amazon SQS, LocalStack, RabbitMQ | Sem conta nem cartão; mesma API do SQS; o código serve para o SQS trocando só o endereço |
| Python + boto3 | Java ou Node com o SDK da AWS | O enunciado traz o exemplo em Python; é o SDK mais direto para o SQS |
| Criar a fila por script Python | AWS CLI | Evita instalar a CLI e configurar variáveis de ambiente no Windows; tem o mesmo efeito |
| Atraso de 0,5 s no consumidor | Sem atraso | Torna visível a divisão do trabalho entre dois consumidores |
| `compose.yaml` | Só `docker run` | Sobe a fila com um comando e documenta a configuração |

## 8. Uso de IA
Uso permitido e declarado (PO-CESAR-021). **Ferramenta:** Claude (Anthropic). **Finalidade:** montar o esqueleto do
projeto (scripts, `compose.yaml`, guia do Docker, roteiro do vídeo) a partir do enunciado e preparar material de estudo
sobre as perguntas. **Validação:** [PREENCHER: o que você executou e conferiu: subiu a fila, rodou os experimentos, conferiu
as saídas e os prints, e reescreveu as respostas com suas palavras.] A IA **não** sugeriu preços nem fontes; as respostas da seção 6 são minhas.
