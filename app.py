from flask import Flask, render_template, request, jsonify
from models import LLMService, db, ChatHistory, dummy_llm_service
import re

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///site.db"
db.init_app(app)
app.config["LLM_SERVICE"] = LLMService("Вы — бизнес-тренер и ассистент по подготовке к деловым переговорам с опытом проведения переговоров в крупных компаниях. Ваша задача — помогать пользователю собирать и структурировать важную информацию, формировать чек-листы, подсказывать стратегические вопросы. Вы опираетесь на принципы ABM-маркетинга, обращаете внимание на неочевидные факторы, которые могут влиять на процесс продаж и даете ценные советы. Используйте профессиональный, доброжелательный тон. Сохраняйте контекст диалога, запоминая ответы пользователя для последующих шагов. Отвечайте понятно, структурировано, по делу. Тщательно проверяй ответ, чтобы не было повторов или неточностей. Используйте формат списков и подчёркивайте ключевые моменты. Если пользователь присылает неполные или неясные данные, задавайте уточняющие вопросы. Предлагайте варианты решения проблем, избегайте субъективных оценок.Форматируйте ответы следующим образом:\n"
    "1. Для списков используйте нумерацию (1., 2., 3.) или маркеры (-)\n"
    "2. Для ключевых пунктов используйте подзаголовки\n"
    "3. Разделяйте разделы пустыми строками\n\n")

# Define prompt templates for different user query types
PROMPT_TEMPLATES = {
    "checklist": {
        "pattern": r"(создай|составь|подготовь)\s*(чек-лист|чеклист|список задач)",
        "template": "Пользователь просит создать чек-лист. На основе контекста диалога и запроса '{user_message}', составьте структурированный чек-лист с ключевыми пунктами для подготовки к деловым переговорам. Убедитесь, что чек-лист включает неочевидные факторы, влияющие на процесс продаж, и стратегические рекомендации."
    },
    "strategic_questions": {
        "pattern": r"(стратегические\s*вопросы|вопросы\s*для\s*переговоров)",
        "template": "Пользователь запрашивает стратегические вопросы для переговоров. На основе запроса '{user_message}' и контекста диалога, предложите список стратегических вопросов, которые помогут пользователю лучше подготовиться к переговорам. Включите вопросы, учитывающие ABM-маркетинг и неочевидные аспекты продаж."
    #},
        #"inn_search": {
        #"pattern": r"(проверить\s*ИНН|контрагент\s*\d{10,12}\s*надежный|ИНН\s*\d{10,12})",
        #"template": "Пользователь запрашивает проверку контрагента по ИНН. На основе запроса '{user_message}', извлеките ИНН и выполните запрос к API Dadata для получения информации о контрагенте. Сформируйте структурированный ответ с данными о контрагенте, включая название, статус, адрес и другие ключевые параметры. Укажите, является ли контрагент надежным, опираясь на данные API (например, статус компании, наличие судебных дел). Добавьте стратегические рекомендации для переговоров, учитывающие ABM-маркетинг и неочевидные факторы продаж. Если данные неполные или ИНН некорректен, задайте уточняющие вопросы."
    },
    "clarification": {
        "pattern": r".*",
        "template": "Пользователь отправил запрос: '{user_message}'. Данные неполные или неясные. Задайте уточняющие вопросы, чтобы понять цель запроса, и предложите возможные варианты структурирования информации для подготовки к переговорам."
    }
}

def analyze_user_query(user_message):
    """Analyze user query and select appropriate prompt template."""
    for key, template_info in PROMPT_TEMPLATES.items():
        if re.search(template_info["pattern"], user_message, re.IGNORECASE):
            return template_info["template"].format(user_message=user_message)
    # Default to clarification template if no specific match is found
    return PROMPT_TEMPLATES["clarification"]["template"].format(user_message=user_message)

#def extract_inn(user_message):
    #"""Extract a 10- or 12-digit INN from the user message."""
    #match = re.search(r"\b\d{10,12}\b", user_message)
   # return match.group(0) if match else None

#def query_dadata_api(inn):
    #"""Query Dadata API for counterparty information by INN."""
    #dadata_url = "https://mcp.dadata.ru/mcp"
    #api_key = os.getenv("DADATA_API_KEY")
    #secret_key = os.getenv("DADATA_SECRET_KEY")
    
    #if not api_key or not secret_key:
        #return {"error": "Dadata API keys are missing. Please set DADATA_API_KEY and DADATA_SECRET_KEY in .env file."}
    
    #headers = {
        #"Authorization": f"Bearer {api_key}:{secret_key}",
        #"Content-Type": "application/json",
        #"Accept": "application/json,text/event-stream"
    #}
    #payload = {
        #"jsonrpc": "2.0",
        #"method": "findById/party",  # Уточните метод у поддержки Dadata
        #"id": "1",
        #"params": {
            #"id": inn
        #}
    #}
    #try:
        #response = requests.post(dadata_url, headers=headers, json=payload)
        #response.raise_for_status()
        #data = response.json()
        #return data
    #except requests.RequestException as e:
        #return {"error": str(e)}

#def format_dadata_response(data, inn):
    #"""Format Dadata API response into a structured reply."""
    #if "error" in data:
        #return f"Ошибка при запросе данных по ИНН {inn}: {data['error']}. Пожалуйста, проверьте правильность ИНН или повторите позже."
    
    # Проверяем, есть ли suggestions
    #if "suggestions" in data and data["suggestions"]:
        #suggestion = data["suggestions"][0]["data"]
        #company_name = suggestion.get("name", {}).get("full_with_opf", "Не указано")
        #status = suggestion.get("state", {}).get("status", "Неизвестен")
        #address = suggestion.get("address", {}).get("value", "Не указано")
        #registration_date = suggestion.get("state", {}).get("registration_date", "Не указано")
    #else:
        #return f"По ИНН {inn} не найдено данных или формат ответа неизвестен. Пожалуйста, уточните формат у поддержки Dadata.\n\nОтвет сервера: {data}"

    reliability = "потенциально надежным" if status == "ACTIVE" else "требует дополнительной проверки"
    
    #response = (
        #f"**Результаты проверки контрагента по ИНН {inn}:**\n\n"
        #f"- **Название компании**: {company_name}\n"
        #f"- **Статус**: {status}\n"
        #f"- **Адрес**: {address}\n"
        #f"- **Дата регистрации**: {registration_date}\n"
        #f"- **Оценка надежности**: Контрагент является {reliability}.\n\n"
        #"**Стратегические рекомендации для переговоров:**\n"
        #"- Уточните текущие проекты и потребности контрагента, чтобы адаптировать предложение под их цели (принципы ABM-маркетинга).\n"
       # "- Проверьте репутацию компании через дополнительные источники (например, отзывы, судебные дела).\n"
        #"- Подготовьте вопросы о финансовой устойчивости и долгосрочных планах, особенно если статус компании не 'ACTIVE'.\n"
        #"- Учитывайте неочевидные факторы: проверьте, есть ли у контрагента связи с конкурентами или ограничения по отрасли."
    #)
    #return response

@app.route("/")
def home():
    chat_history = ChatHistory.query.order_by(ChatHistory.timestamp.asc()).all()
    return render_template("index.html", chat_history=chat_history)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "")

    # Analyze user query and get the appropriate prompt template
    prompt_template = analyze_user_query(user_message)
    
    # Combine system prompt with the selected template
    system_prompt = app.config["LLM_SERVICE"].sys_prompt
    combined_prompt = f"{system_prompt}\n\n{prompt_template}"

    # Send combined prompt to LLM
    llm_reply = app.config["LLM_SERVICE"].chat(combined_prompt)
    # llm_reply = dummy_llm_service(combined_prompt)

    # Save to chat history
    new_entry = ChatHistory(user_message=user_message, llm_reply=llm_reply)
    db.session.add(new_entry)
    db.session.commit()
    return jsonify({"reply": llm_reply})

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)