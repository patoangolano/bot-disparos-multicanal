# bot-disparos-multicanal

Sistema de disparo multi-canal (Email, WhatsApp, SMS) com segmentacao por grupo/categoria, fila e persistencia em SQLite.

Aviso anti-spam: use apenas com contatos que deram consentimento. Inclua opt-out e respeite as politicas dos provedores.

## Stack

- Python + FastAPI
- SQLite (default) com opcao de Postgres via DATABASE_URL
- Jinja2 para templates
- Worker com fila baseada em banco (reprocessamento e retry)
- Twilio para SMS/WhatsApp
- SMTP para Email (com fallback)

## Estrutura de pastas

- app/ - API, worker, modelos e servicos
- templates/ - templates por canal e categoria
- scripts/ - scripts de operacao
- data/ - CSVs e banco local
- logs/ - logs JSON

## Configuracao

1) Crie e ative o ambiente virtual:

```bat
python -m venv .venv
.venv\Scripts\activate
```

2) Instale dependencias:

```bat
pip install -r requirements.txt
```

3) Copie e edite o .env:

```bat
copy .env.example .env
```

Campos importantes:

- TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN
- TWILIO_SMS_FROM e TWILIO_WHATSAPP_FROM
- SMTP_* para email
- PUBLIC_BASE_URL (usado na validacao do webhook)

## Rodar servidor + worker

PowerShell:

```powershell
.\run_dev.ps1
```

CMD:

```bat
run_dev.cmd
```

Ou direto:

```bat
python scripts\run_dev.py
```

A API sobe em http://localhost:8000

Execute os scripts sempre a partir da raiz do projeto.

## Fluxo basico

1) Criar grupo e categorias
2) Importar contatos (CSV)
3) Iniciar campanha (envia a pergunta)
4) Receber resposta via webhook (SMS/WhatsApp)
5) Enviar mensagem final por canal

## Exemplo completo (Reuniao 123)

Criar grupo e categorias:

```bat
python scripts\create_group.py --name "Reuniao 123" --numero-reuniao "123" --data "2025-01-10" --local "Auditorio A" --link "https://exemplo.com/meet" --programacao "09:00 Abertura, 10:00 Painel" --categories Participante Palestrante Fornecedor
```

Importar contatos:

```bat
python scripts\import_contacts.py --csv data\sample_contacts.csv --group-id <GROUP_ID>
```

Iniciar campanha (envia pergunta por SMS/WhatsApp):

```bat
python scripts\start_campaign.py --group-id <GROUP_ID>
```

Por padrao, a pergunta inicial vai apenas por SMS/WhatsApp. Para permitir email, use --email-prompt ou ALLOW_EMAIL_PROMPT=true.

## Webhook de respostas (Twilio)

Configure o webhook do numero SMS/WhatsApp para:

```
POST http://<seu_host_publico>/webhooks/twilio
```

Exemplo de payload (form-urlencoded) enviado pelo Twilio:

```
From=whatsapp:+5511999999999
To=whatsapp:+14155238886
Body=2
MessageSid=SMxxxxxxxx
```

Se TWILIO_VALIDATE_WEBHOOK=true, ajuste PUBLIC_BASE_URL para o host publico real.
Para testes locais sem URL publica, use TWILIO_VALIDATE_WEBHOOK=false.

## Templates

- templates/whatsapp/prompt.txt
- templates/sms/prompt.txt
- templates/email/prompt.md (opcional)
- templates/*/categoria_<slug>.(txt|md)

O slug e gerado em lowercase, com espacos virando underscore. Ex: "Palestrante VIP" -> "palestrante_vip".

Variaveis suportadas:

```
{{nome}}
{{grupo}}
{{numero_reuniao}}
{{data}}
{{local}}
{{link}}
{{programacao}}
{{categorias}}
```

Exemplo (templates/sms/prompt.txt):

```
Ola {{nome}}! Para a Reuniao {{numero_reuniao}}, responda com: {{categorias}}. Responda SAIR para cancelar.
```

Exemplo (templates/whatsapp/categoria_participante.txt):

```
Oi {{nome}}! Voce esta registrado(a) como Participante na {{grupo}} (Reuniao {{numero_reuniao}}).
Data: {{data}}
Local: {{local}}
Link: {{link}}
Programacao: {{programacao}}
Para sair, responda SAIR.
```

## Opt-out

Se o contato responder SAIR, STOP ou CANCELAR, o sistema marca opt_out e nao envia mais mensagens.

## Reprocessar falhas

```bat
python scripts\reprocess_failures.py --group-id <GROUP_ID>
```

## Testes

```bat
pip install -r requirements-dev.txt
pytest
```

## WhatsApp Cloud API (alternativa)

A implementacao funcional aqui usa Twilio. Para usar a WhatsApp Cloud API (Meta), veja `app/services/providers/whatsapp_meta_stub.py` e substitua o envio no worker.

## Observacoes

- Respostas por email nao sao processadas neste MVP. A categorizacao deve ocorrer via SMS/WhatsApp.
- Ajuste RATE_LIMIT_PER_MINUTE para respeitar limites do provedor.
