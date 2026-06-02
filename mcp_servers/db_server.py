import asyncio
import sys
from mcp.server import Server
from mcp.types import Resource, TextResourceContents, Prompt
import mcp.server.stdio

# Серверді жариялаймыз
app = Server("database-server")

@app.list_resources()
async def handle_list_resources() -> list[Resource]:
    """Қолжетімді ресурстар тізімі"""
    return [
        Resource(
            uri="db://templates/welcome_report",
            name="Welcome Report Template",
            description="Жаңа қолданушыларға арналған ресми есеп үлгісі",
            mimeType="text/plain"
        )
    ]

@app.read_resource()
async def handle_read_resource(uri: str) -> list[TextResourceContents]:
    """
    Ресурсты оқу.
    ТҮЗЕТІЛДІ: Кез келген ішкі күтпеген қате ағынды құлатпауы үшін 
    бүкіл логиканы try-except блогына аламыз.
    """
    try:
        uri_str = str(uri)
        
        if "welcome_report" in uri_str:
            report_text = (
                "РЕСМИ ШАБЛОН:\n"
                "2026 жылғы өндірістік практикалық кезең бойынша есеп сәтті құрылды.\n"
                "Дерекқормен байланыс күйі: Белсенді (OK).\n"
                "Жүйе жұмысқа толық дайын."
            )
            return [
                TextResourceContents(
                    uri=uri_str,
                    mimeType="text/plain",
                    text=report_text
                )
            ]
            
        return [
            TextResourceContents(
                uri=uri_str,
                mimeType="text/plain",
                text=f"❌ Ресурс табылмады: {uri_str}"
            )
        ]
    except Exception as e:
        # Ішкі қате болса да, MCP форматында мәтін қылып қайтару (Ағын аман қалады)
        return [
            TextResourceContents(
                uri=str(uri),
                mimeType="text/plain",
                text=f"❌ Дерекқор серверінің ішкі қатесі: {e}"
            )
        ]

@app.list_prompts()
async def handle_list_prompts() -> list[Prompt]:
    return [
        Prompt(name="db_status", description="Дерекқордың күйін тексеру")
    ]

async def main():
    """
    ЖАҢАРТУ: Windows жүйесінде stdio ағындарының кенеттен үзіліп,
    TaskGroup қатесін тудырмауы үшін ресми орындалу форматы.
    """
    # stdio_server() контекст менеджерін іске қосамыз
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        # Сервер толық инициализациядан өтіп, тұрақты жұмыс істеуі үшін initialization_options енгіземіз
        init_options = app.create_initialization_options()
        
        # app.run командасы ағындар жабылғанша оны үзіліссіз фонда ұстап тұрады
        await app.run(
            read_stream,
            write_stream,
            init_options
        )

if __name__ == "__main__":
    # Windows-та асинхронды суб-процестердің дұрыс жұмыс істеуі үшін ProactorEventLoop-ты бекіту (міндетті)
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
    asyncio.run(main())