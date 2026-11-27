# Atividade individual 2 · Mensageria (fila compatível com o Amazon SQS)

**Infraestrutura de Software · ADS · CESAR School · 2026.2**
**Autor:** Priscila Maciel de Lima
**Vídeo (até 3 min):** [[https://youtu.be/UkqHlr2N3pE?feature=shared]]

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



**1. Por que o consumidor só apaga a mensagem depois de processar? O que aconteceria se apagasse antes?**

Quando o consumidor recebe uma mensagem, ela não sai da fila. Ela só fica invisível para os outros consumidores durante o visibility timeout. Quem remove a mensagem de vez é o `delete_message`, que confirma para a fila que o trabalho foi concluído. No `consumidor.py`, o `delete_message` fica dentro do `try`, logo depois do `processar()`. Se o processamento der erro, o delete não chega a rodar, e a mensagem volta para a fila para uma nova tentativa. Se o consumidor apagasse antes de processar e depois falhasse (por exemplo, caísse no meio da geração da guia), a mensagem já teria saído da fila. O pedido de guia do hospital se perderia sem que ninguém percebesse.

**2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida? O que a documentação do SQS diz sobre ordem nas filas padrão?**

O trabalho se dividiu igualmente: o consumidor com PID 26832 gerou 10 guias (R-002 e de R-012 a R-020), e o de PID 4408 gerou as outras 10 (R-001 e de R-003 a R-011). Cada mensagem foi para um só consumidor, nenhuma guia saiu repetida. A ordem global não foi mantida. A R-001 e a R-002 foram para consumidores diferentes, e os dois processaram em paralelo, então as guias não saíram na sequência de 001 a 020. A mensagem inválida também alternou entre os dois. A documentação da AWS diz que a fila padrão faz uma ordenação de "melhor esforço": o SQS tenta entregar as mensagens na ordem em que foram enviadas, mas não garante isso. Quando a ordem é obrigatória, a aplicação tem que tratar a reordenação por conta própria ou usar filas FIFO, que garantem ordem estrita.

**3. A fila padrão garante entrega pelo menos uma vez, e a mesma mensagem pode chegar duas vezes. O que isso exige do consumidor? Como o tornariam idempotente?**

"Pelo menos uma vez" quer dizer que a mensagem não se perde, mas pode chegar repetida. Por exemplo: o consumidor gera a guia e cai antes do `delete_message`. A mensagem volta para a fila e é processada de novo. Por isso o consumidor precisa ser idempotente, ou seja, processar a mesma mensagem uma ou várias vezes tem que dar o mesmo resultado. No Rota Vital, eu usaria o `requisicaoId` como chave. Antes de gerar a guia, o consumidor verifica se já existe uma guia para aquele `requisicaoId`. Se já existir, ele não gera outra, só apaga a mensagem. Em produção, esse controle ficaria em um banco de dados, com o `requisicaoId` como chave única, para continuar valendo mesmo se o consumidor reiniciar.

**4. Expliquem o visibility timeout com o que viram na mensagem inválida. Para que serve uma DLQ?**

O visibility timeout é o tempo em que uma mensagem recebida fica escondida dos outros consumidores enquanto alguém trabalha nela. Na nossa fila, são 15 segundos. A mensagem inválida não tem `requisicaoId`, então o `processar()` sempre falha e ela nunca é apagada. No experimento, ela reapareceu a cada 15 segundos, e o `ApproximateReceiveCount` subiu a cada vez: 1, 2, 3, até passar de 20. Com dois consumidores, ela alternou entre eles (as contagens ímpares num PID e as pares no outro). Isso mostra que, quando o tempo acaba, qualquer consumidor pode pegar a mensagem de novo. O problema é que ela volta para sempre e gasta processamento à toa. A DLQ (fila de mensagens mortas) resolve isso: depois de um número máximo de tentativas (`maxReceiveCount`, que é 3 no nosso opcional), a mensagem é movida para a DLQ. Lá ela fica guardada para alguém analisar e não atrapalha mais as outras.

**5. No Rota Vital, qual a diferença entre o hospital chamar a emissão de guia diretamente (síncrono) e passar por uma fila (assíncrono)? O que se ganha e o que se perde?**

No modo síncrono, o hospital chama o serviço de guias e espera a resposta. Se o serviço estiver fora do ar ou lento, o pedido falha ou trava na hora. No modo assíncrono, o hospital só publica o pedido na fila e segue em frente, e os consumidores geram a guia no ritmo deles.

O que se ganha:
- **Tolerância a falhas:** se o serviço de guias cair, os pedidos ficam esperando na fila e são processados quando ele voltar. Nenhum pedido de transporte se perde.
- **Absorção de picos:** se vários hospitais pedirem guias ao mesmo tempo, a fila segura a demanda, e dá para subir mais consumidores para dividir o trabalho, como no experimento com dois.
- **Desacoplamento:** o sistema do hospital não depende de o serviço de guias estar disponível naquele instante.

O que se perde:
- **Resposta imediata:** o hospital não recebe a guia na hora. É preciso consultar depois ou receber uma notificação, o que pesa num caso urgente.
- **Ordem garantida:** na fila padrão, as guias podem sair fora de ordem, como vimos.
- **Simplicidade:** o sistema ganha mais peças para tratar, como mensagens duplicadas (o que exige idempotência), mensagens inválidas (o que exige uma DLQ) e o monitoramento da fila.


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
sobre as perguntas.**Validação:** executei todo o projeto no meu notebook pessoal (Windows, Docker Desktop 28.5 e Python 3.14). Conferi a instalação do Docker com `docker run hello-world`, subi o ElasticMQ com `docker run` e criei o ambiente virtual com o boto3. Rodei o `criar_fila.py` e confirmei a fila `guias` com `VisibilityTimeout: 15`. No experimento 1, um consumidor gerou as 20 guias e a mensagem inválida voltou a cada 15 s, com o `ApproximateReceiveCount` subindo até 22. No experimento 2, dois consumidores (PIDs 26832 e 4408) dividiram as guias em 10 e 10, sem manter a ordem global, e a mensagem inválida alternou entre eles. Rodei o `demo_video.py` para gravar o vídeo e tirei os prints da pasta `evidencias/`. As respostas da seção 6 foram redigidas com apoio do Claude a partir dos resultados desses experimentos; revisei o texto e ajustei o que foi necessário. A IA não sugeriu preços nem fontes, as respostas da seção 6 são minhas.
