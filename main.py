import os
import asyncio
import socket
from downloader import TelegramDownloader
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.rule import Rule
from rich.text import Text
from rich import box as rich_box

console = Console()

# ─── Layout Constants ────────────────────────────────────────────────────────
COL_IDX   = 4   # "#" index column
COL_TIPO  = 7   # type column
COL_NOME  = 36  # name column
COL_ID    = 16  # id column

import time
from rich.live import Live

def print_banner():
    # Nova Fonte mais imponente
    ascii_art = """
 ▀█▀ █▀▀ █   █▀▀ █▀▀ █▀█ █▀█ █▀▄▀█
  █  █▀▀ █   █▀▀ █ █ █▀▄ █▀█ █ ▀ █
  ▀  ▀▀▀ ▀▀▀ ▀▀▀ ▀▀▀ ▀ ▀ ▀ ▀ ▀   ▀
 █▀▄ █▀█ █▄█ █▄░█ █   █▀█ █▀█ █▀▄ █▀▀ █▀█
 █▄▀ █▄█ █ █ █ ▀█ █▄▄ █▄█ █▀█ █▄▀ ██▄ █▀▄
    """
    
    banner_text = Text.assemble(
        ("\n", ""),
        (ascii_art, "bold bright_cyan"),
        ("\n", ""),
        ("             by Josué Silva              \n", "bold yellow italic"),
    )
    
    panel = Panel(
        banner_text,
        border_style="bright_blue",
        padding=(1, 2),
        subtitle="[bold white]Archive System v2.0[/bold white]",
        subtitle_align="right",
        box=rich_box.DOUBLE
    )
    console.print(panel)
    
    # Texto Animado (Slogan com efeito Typewriter)
    slogan = "Sua ferramenta definitiva para arquivamento de midia do Telegram..."
    with Live(console=console, refresh_per_second=20) as live:
        for i in range(len(slogan) + 1):
            live.update(Text(slogan[:i], style="italic dim white"))
            time.sleep(0.03)
        time.sleep(0.5)

    # Sequencia de Boot rapida
    with Live(console=console, refresh_per_second=10) as live:
        steps = ["Kernel OK", "Network OK", "API Sync OK", "Sessao OK", "PRONTO!"]
        combined_steps = ""
        for step in steps:
            combined_steps += f"[bold green]✓[/bold green] {step}  "
            live.update(Panel(combined_steps, border_style="dim", expand=False))
            time.sleep(0.2)


async def run_startup_check():
    table = Table(
        title="[bold]Checklist de Inicializacao[/bold]",
        show_header=False,
        box=rich_box.SIMPLE,
        padding=(0, 1),
    )
    table.add_column("Status", width=6, justify="center")
    table.add_column("Item", style="white")

    env_exists = os.path.exists(".env")
    api_id     = os.getenv("API_ID")
    api_hash   = os.getenv("API_HASH")
    download_dir = os.getenv("DOWNLOAD_DIR", "./downloads")

    def ok(cond): return "[bold green] OK [/bold green]" if cond else "[bold red]ERRO[/bold red]"

    table.add_row(ok(env_exists),       "Arquivo .env encontrado")
    table.add_row(ok(api_id and api_hash), "Credenciais da API configuradas (ID / Hash)")

    dir_ok = False
    try:
        os.makedirs(download_dir, exist_ok=True)
        dir_ok = True
    except Exception:
        pass
    table.add_row(ok(dir_ok), f"Pasta de downloads acessivel ({download_dir})")

    net_ok = False
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=3)
        net_ok = True
    except Exception:
        pass
    table.add_row(ok(net_ok), "Conexao com a Internet")

    console.print(table)
    console.print()

    return bool(env_exists and api_id and api_hash)


def _trunc(text: str, width: int) -> str:
    """Trunca texto para um width fixo em caracteres ASCII (sem emojis)."""
    text = text.replace("\n", " ").strip()
    if len(text) > width:
        return text[: width - 2] + ".."
    return text


async def select_channel_interactive(downloader):
    """Seletor interativo de canal. Retorna o entity escolhido ou None."""
    import questionary

    offset_date       = None
    all_dialogs: list = []
    filter_type       = "Todos"

    # Estilos do questionary (sem cores que causam erros)
    selector_style = questionary.Style([
        ("selected",    "fg:cyan bold"),
        ("pointer",     "fg:cyan bold"),
        ("highlighted", "fg:cyan"),
        ("answer",      "fg:green bold"),
        ("separator",   "fg:gray"),
        ("instruction", "fg:gray"),
    ])

    while True:
        # ── Carregar mais diálogos se necessário ─────────────────────────────
        if not all_dialogs or offset_date is not None:
            with console.status("[cyan]Carregando canais...[/cyan]"):
                new = await downloader.client.get_dialogs(
                    limit=40, offset_date=offset_date
                )
            if new:
                all_dialogs.extend(new)
                offset_date = None
            else:
                console.print("[yellow]Fim da lista de canais.[/yellow]")

        # ── Filtrar ──────────────────────────────────────────────────────────
        filtered = []
        for d in all_dialogs:
            if filter_type == "Todos":
                filtered.append(d)
            elif filter_type == "Canais" and d.is_channel:
                filtered.append(d)
            elif filter_type == "Grupos" and d.is_group:
                filtered.append(d)

        # ── Cabeçalho fixo (texto puro, sem emoji nas colunas) ────────────────
        console.print()
        console.print(Rule(f"[bold cyan]Canais disponiveis — {len(filtered)} | Filtro: {filter_type}[/bold cyan]"))

        header = (
            f"  {'#':<{COL_IDX}}"
            f"{'TIPO':<{COL_TIPO}}"
            f"{'NOME DO CANAL':<{COL_NOME}}"
            f"{'ID':<{COL_ID}}"
        )
        console.print(f"[bold magenta]{header}[/bold magenta]")
        console.print(f"[dim]  {'─' * (COL_IDX + COL_TIPO + COL_NOME + COL_ID)}[/dim]")

        # ── Montar choices SEM emojis nas colunas ─────────────────────────────
        choices = []
        for i, d in enumerate(filtered, 1):
            tipo = "CANAL" if d.is_channel else "GRUPO" if d.is_group else "PRIV"
            nome = _trunc(d.title, COL_NOME - 1)
            row  = (
                f"  {str(i):<{COL_IDX}}"
                f"{tipo:<{COL_TIPO}}"
                f"{nome:<{COL_NOME}}"
                f"{d.id}"
            )
            choices.append(questionary.Choice(title=row, value=d))

        # ── Opções de controle (texto simples, sem caixas) ────────────────────
        choices += [
            questionary.Separator(""),
            questionary.Choice("[Buscar por nome]", value="search"),
            questionary.Choice(f"[Filtrar: {filter_type}]", value="filter"),
            questionary.Choice("[Carregar mais]",    value="next"),
            questionary.Choice("[Sair]",             value="exit"),
        ]

        selected = await questionary.select(
            "Selecione com as setas e pressione Enter:",
            choices=choices,
            use_shortcuts=False,
            pointer=">>",
            style=selector_style,
        ).ask_async()

        # ── Tratar resposta ───────────────────────────────────────────────────
        if selected is None or selected == "exit":
            return None

        if selected == "next":
            offset_date = all_dialogs[-1].date
            continue

        if selected == "filter":
            filter_type = await questionary.select(
                "Mostrar apenas:",
                choices=["Todos", "Canais", "Grupos"],
                style=selector_style,
            ).ask_async() or "Todos"
            continue

        if selected == "search":
            query = await questionary.text(
                "Termo de busca:", style=selector_style
            ).ask_async()
            if not query:
                continue

            results = [d for d in all_dialogs if query.lower() in d.title.lower()]
            if not results:
                console.print("[yellow]Nenhum resultado encontrado.[/yellow]")
                continue

            search_choices = []
            for d in results:
                tipo = "CANAL" if d.is_channel else "GRUPO" if d.is_group else "PRIV"
                nome = _trunc(d.title, 40)
                search_choices.append(
                    questionary.Choice(title=f"{tipo:<7} {nome:<40} {d.id}", value=d)
                )
            search_choices.append(questionary.Choice("[Voltar]", value="back"))

            pick = await questionary.select(
                "Resultados:",
                choices=search_choices,
                use_shortcuts=False,
                pointer=">>",
                style=selector_style,
            ).ask_async()

            if pick == "back" or pick is None:
                continue
            selected = pick

        # Canal escolhido
        if hasattr(selected, "id"):
            return selected


async def main():
    load_dotenv()
    print_banner()

    if not await run_startup_check():
        console.print("[bold red]Falha no checklist. Corrija seu .env e tente novamente.[/bold red]")
        return

    api_id   = os.getenv("API_ID")
    api_hash = os.getenv("API_HASH")
    channel_id = os.getenv("CHANNEL_IDENTIFIER", "").strip()
    limit    = int(os.getenv("LIMIT", 0)) or None

    session_path = os.path.join("sessions", "telegram_downloader")
    downloader   = TelegramDownloader(int(api_id), api_hash, session_name=session_path)

    try:
        await downloader.start()

        # ── Modo seletor ──────────────────────────────────────────────────────
        if not channel_id:
            entity = await select_channel_interactive(downloader)
            if entity is None:
                console.print("[dim]Saindo...[/dim]")
                return
        else:
            # ── Modo direto (ID no .env) ──────────────────────────────────────
            entity = await downloader.get_entity(channel_id)
            if not entity:
                console.print(f"[red]Canal nao encontrado:[/red] {channel_id}")
                return

        # ── Info do canal ─────────────────────────────────────────────────────
        info = Table(box=rich_box.ROUNDED, show_header=False, padding=(0, 1))
        info.add_column("Campo", style="cyan", width=12)
        info.add_column("Valor", style="white")
        info.add_row("Titulo", getattr(entity, "title", "N/A"))
        info.add_row("ID",     str(entity.id))
        if getattr(entity, "username", None):
            info.add_row("Username", f"@{entity.username}")
        console.print()
        console.print(Panel(info, title="[bold cyan]Canal Alvo[/bold cyan]", border_style="cyan"))

        # ── Download ──────────────────────────────────────────────────────────
        await downloader.download_messages(entity, limit=limit)

    except Exception as e:
        console.print(f"[bold red]Erro inesperado:[/bold red] {e}")
    finally:
        await downloader.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        console.print("\n[dim]Encerrado pelo usuario. Ate logo![/dim]")
