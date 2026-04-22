# Telegram Media Downloader 🚀

Este projeto baixa automaticamente vídeos e arquivos (incluindo arquivos divididos como `.001`, `.002`, etc.) de canais do Telegram.

## Como Usar

### 1. Configuração de Credenciais
1. Vá para [my.telegram.org](https://my.telegram.org) e faça login.
2. Clique em **API development tools** e crie uma nova aplicação (pode colocar qualquer nome).
3. Você receberá um **api_id** e um **api_hash**.

### 2. Configuração do Projeto
1. Copie o arquivo `.env.example` para um novo arquivo chamado `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edite o arquivo `.env` com suas credenciais e o identificador do canal (ex: `@nome_do_canal` ou o link completo).

### 3. Rodando com Docker (Recomendado)
Para a **primeira execução** (onde você precisa fazer login), use o comando abaixo para que o terminal aceite sua digitação:

```bash
docker-compose run downloader
```

Após o login ser concluído e a sessão salva, você pode rodar em segundo plano normalmente:

```bash
docker-compose up -d
```

### 4. Rodando Localmente (Sem Docker)
1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Rode o script:
   ```bash
   python main.py
   ```

## Funcionalidades
- ✅ **Vídeos**: Baixa vídeos curtos e longos.
- ✅ **Arquivos**: Baixa `.zip`, `.rar`, e partes divididas (`.001`, `.002`).
- ✅ **Barra de Progresso**: Mostra o status em tempo real.
- ✅ **Resumo**: Pula arquivos que já foram baixados.
- ✅ **Persistência**: Mantém a sessão do Telegram salva para não pedir login toda vez.
