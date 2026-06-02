import asyncio
# Дерекқор серверіндегі дайын функцияларды тікелей импорттаймыз
from mcp_servers.db_server import handle_list_resources, handle_read_resource, handle_list_prompts

class MCPAggregator:
    def __init__(self):
        pass

    async def get_mcp_resources(self):
        """
        Ресурстар тізімін тікелей шақыру (Ешқандай TaskGroup қатесі мүмкін емес).
        Windows I/O шектеулерін толық айналып өтеді.
        """
        try:
            # db_server-дегі handle_list_resources() функциясын тікелей асинхронды шақырамыз
            resources = await handle_list_resources()
            
            output = []
            for r in resources:
                # Ресми Resource объектісінің аттрибуттарын қауіпсіз оқу
                r_name = getattr(r, 'name', 'Unknown')
                r_uri = getattr(r, 'uri', '')
                r_desc = getattr(r, 'description', '')
                output.append(f"🔹 {r_name} ({r_uri}) - {r_desc}")
            
            return output
        except Exception as e:
            return [f"❌ Ресурстар тізімін алу сәтсіз аяқталды: {e}"]

    async def read_mcp_resource(self, uri: str):
        """
        Ресурсты тікелей db_server функциясы арқылы қауіпсіз оқу.
        """
        try:
            # db_server-дегі handle_read_resource() функциясын тікелей шақырамыз
            contents = await handle_read_resource(uri)
            
            if contents and isinstance(contents, list):
                item = contents[0]
                # TextResourceContents ішіндегі мәтінді аламыз
                return getattr(item, 'text', str(item))
            
            return "Бос мазмұн"
        except Exception as e:
            return f"❌ Ресурсты оқу кезінде ішкі қате: {e}"

    async def discover_all_tools(self):
        """Телеграмдағы басқа командалар құламауы үшін уақытша бос тізім"""
        return []

    async def get_mcp_prompts(self):
        """
        ЖАҢАДАН ҚОСЫЛДЫ: Дерекқор серверіндегі дайын промпттарды тікелей шақыру.
        Windows суб-процесс жанжалдарын толық айналып өтеді.
        """
        try:
            # db_server-дегі handle_list_prompts() функциясын тікелей шақырамыз
            prompts = await handle_list_prompts()
            
            output = []
            for p in prompts:
                # Ресми Prompt объектісінің аттрибуттарын қауіпсіз оқу
                p_name = getattr(p, 'name', 'Unknown')
                p_desc = getattr(p, 'description', '')
                output.append(f"💡 `{p_name}` - {p_desc}")
            return output
        except Exception as e:
            return [f"❌ Промпттарды алу сәтсіз аяқталды: {e}"]