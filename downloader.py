import os
import asyncio
from telethon import TelegramClient
from telethon.tl.types import MessageMediaDocument
from rich.progress import (
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    DownloadColumn,
    TransferSpeedColumn,
    TimeRemainingColumn,
)
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from dotenv import load_dotenv

load_dotenv()
console = Console()


class TelegramDownloader:
    def __init__(self, api_id, api_hash, session_name="session_name"):
        self.client       = TelegramClient(session_name, api_id, api_hash)
        self.download_dir = os.getenv("DOWNLOAD_DIR", "./downloads")
        os.makedirs(self.download_dir, exist_ok=True)

    async def start(self):
        await self.client.start()
        console.print("[bold green]✓[/bold green] Sessao iniciada com sucesso.")

    async def get_entity(self, identifier):
        try:
            # Preenche o cache de dialogs para canais privados
            await self.client.get_dialogs()

            # Link tipo t.me/c/12345/678
            if isinstance(identifier, str) and "/c/" in identifier:
                parts = identifier.split("/")
                idx   = parts.index("c")
                if len(parts) > idx + 1:
                    identifier = int(f"-100{parts[idx + 1]}")

            # Número puro em string
            elif isinstance(identifier, str) and (
                identifier.lstrip("-").isdigit()
            ):
                identifier = int(identifier)

            return await self.client.get_entity(identifier)

        except Exception as e:
            console.print(f"[bold red]Erro ao resolver canal:[/bold red] {e}")
            return None

    async def download_messages(self, entity, limit=None):
        title = getattr(entity, "title", str(entity.id))
        
        # Sanitizar nome da pasta (remover caracteres ilegais)
        folder_name = "".join([c for c in title if c.isalnum() or c in (' ', '.', '_', '-')]).strip()
        channel_path = os.path.join(self.download_dir, folder_name)
        os.makedirs(channel_path, exist_ok=True)

        console.print()
        console.print(Rule(f"[bold cyan]Baixando: {title}[/bold cyan]"))
        console.print(f"[dim]    Diretorio: {channel_path}[/dim]")
        console.print("[dim]    (Dica: Aperte Ctrl+C a qualquer momento para pausar)[/dim]")
        console.print()

        downloaded = 0
        skipped    = 0
        errors     = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[cyan]{task.description}[/cyan]"),
            BarColumn(bar_width=30),
            TaskProgressColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=console,
            transient=False,
        ) as progress:

            async for message in self.client.iter_messages(entity, limit=limit):
                if not message.media or not message.file:
                    continue

                # Descobrir nome do arquivo
                file_name = None
                if isinstance(message.media, MessageMediaDocument):
                    file_name = message.file.name

                if not file_name:
                    file_name = f"media_{message.id}"
                    if message.video:
                        file_name += ".mp4"

                output_path = os.path.join(channel_path, file_name)

                if os.path.exists(output_path):
                    console.print(
                        f"  [dim]SKIP[/dim]  [dim]{file_name}[/dim]"
                    )
                    skipped += 1
                    continue

                file_size = message.file.size or 0
                task_id   = progress.add_task(
                    f"{file_name[:50]}", total=file_size or None
                )

                def make_callback(tid):
                    def _cb(current, total):
                        progress.update(tid, completed=current, total=total or file_size)
                    return _cb

                try:
                    await self.client.download_media(
                        message,
                        file=output_path,
                        progress_callback=make_callback(task_id),
                    )
                    progress.update(task_id, description=f"[green]OK[/green]  {file_name[:50]}")
                    downloaded += 1

                except (KeyboardInterrupt, asyncio.CancelledError):
                    # Menu de Pausa
                    progress.stop() # Para a barra de progresso para mostrar o menu
                    console.print("\n[bold yellow]⏸  Download Pausado (Interrupcao detectada)[/bold yellow]")
                    
                    import questionary
                    action = await questionary.select(
                        "O que deseja fazer?",
                        choices=[
                            questionary.Choice("▶️  Continuar download", value="resume"),
                            questionary.Choice("⏭️  Pular este arquivo", value="skip"),
                            questionary.Choice("⏹️  Parar download deste canal", value="stop"),
                            questionary.Choice("❌  Sair do script", value="exit"),
                        ]
                    ).ask_async()

                    if action == "resume":
                        console.print("[green]Retomando de onde parou...[/green]")
                        progress.start()
                        
                        # Calculamos o offset (quanto já temos no disco)
                        current_offset = os.path.getsize(output_path) if os.path.exists(output_path) else 0
                        
                        try:
                            # Abrimos o arquivo em modo 'append' (ab) para continuar o download
                            with open(output_path, 'ab') as f:
                                # iter_download é mais robusto para retomada com offset
                                async for chunk in self.client.iter_download(
                                    message.media,
                                    offset=current_offset,
                                    request_size=1024*1024 # 1MB por pedaço
                                ):
                                    f.write(chunk)
                                    current_offset += len(chunk)
                                    progress.update(task_id, completed=current_offset, total=file_size)
                                    
                            progress.update(task_id, description=f"[green]OK[/green]  {file_name[:50]}")
                            downloaded += 1
                        except (KeyboardInterrupt, asyncio.CancelledError):
                            # Se ele interromper de novo, chamamos a função recursivamente ou tratamos
                            console.print("[yellow]Interrompido novamente.[/yellow]")
                            return await self.download_messages(entity, limit=limit) # Reinicia o loop de controle
                    
                    elif action == "skip":
                        console.print("[yellow]Arquivo pulado pelo usuario.[/yellow]")
                        if os.path.exists(output_path): os.remove(output_path)
                        skipped += 1
                        progress.start()
                        continue
                    elif action == "stop":
                        console.print("[bold red]Download do canal interrompido.[/bold red]")
                        return
                    else:
                        raise SystemExit # Sai do script
                
                except Exception as e:
                    progress.update(task_id, description=f"[red]ERRO[/red] {file_name[:50]}")
                    console.print(f"  [red]Erro ao baixar {file_name}:[/red] {e}")
                    errors += 1

        # Resumo final
        console.print()
        console.print(
            f"[bold green]Download concluido.[/bold green]  "
            f"[green]{downloaded} baixados[/green]  |  "
            f"[yellow]{skipped} pulados[/yellow]  |  "
            f"[red]{errors} erros[/red]"
        )

    async def disconnect(self):
        await self.client.disconnect()
