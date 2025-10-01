import os
import secrets
import uvicorn
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from openpyxl import Workbook
from openpyxl.chart import LineChart, BarChart, Reference
import psycopg

app = FastAPI()

GEMINI_API_KEY = 'AIzaSyC3bKIoW-GlEBDgLJ6FwOxWrfBM4cm6PnY'

llm = ChatGoogleGenerativeAI(
    model="models/gemini-2.5-flash",
    google_api_key=GEMINI_API_KEY
)

DB_NAME = "bankproject"
DB_USER = "postgres"
DB_PASSWORD = "1"
DB_HOST = "localhost"

def get_db_connection():
    try:
        conn = psycopg.connect(
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST
        )
        return conn
    except psycopg.OperationalError as e:
        raise HTTPException(status_code=500, detail=f"Database connection error: {e}")

with open("system_prompt.txt", "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

@tool
def run_sql_query(query: str) -> str:
    """
    SQL so‘rovni bajaradi va natijani qaytaradi.
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                if query.strip().lower().startswith("select"):
                    rows = cur.fetchall()
                    colnames = [desc[0] for desc in cur.description]
                    result = [dict(zip(colnames, row)) for row in rows]
                    return json.dumps(result, ensure_ascii=False, indent=2)
                else:
                    conn.commit()
                    return "✅ Query muvaffaqiyatli bajarildi."
    except Exception as e:
        return f"❌ Xatolik: {e}"

@tool
def create_excel_with_chart(
    data,
    filename,
    chart_type=None,
    chart_title=None,
    x_axis=None,
    y_axis=None
):
    """
    Excel fayl yaratadi va agar chart parametrlari berilsa, grafik chizadi.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Ma'lumotlar"

    for row in data:
        ws.append(row)

    # chart_type string bo'lsa, obyektga aylantiramiz
    chart_types = {"BarChart": BarChart, "LineChart": LineChart}
    if chart_type and chart_title and x_axis and y_axis:
        chart_cls = chart_types.get(chart_type)
        if chart_cls:
            chart = chart_cls()
            chart.title = chart_title
            chart.x_axis.title = x_axis
            chart.y_axis.title = y_axis
            values = Reference(ws, min_col=2, min_row=1, max_col=len(data[0]), max_row=len(data))
            categories = Reference(ws, min_col=1, min_row=2, max_row=len(data))
            chart.add_data(values, titles_from_data=True)
            chart.set_categories(categories)
            ws.add_chart(chart, "E10")

    wb.save(filename)
    return f"{filename} yaratildi!"

TOOLS = {
    "run_sql_query": run_sql_query,
    "create_excel_with_chart": create_excel_with_chart
}

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    response: dict
    session_id: str

@app.post("/chat", response_model=ChatResponse)
async def chat_with_gemini(request: ChatRequest):
    """Agent qat'iy oqim asosida ishlaydi."""

    filename = str(secrets.randbelow(10**16 - 10**15) + 10**15) + ".xlsx"

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=request.message)
    ]

    # 1. LLM'dan query olish
    query_msg = llm.invoke(messages)
    # Natija list bo‘lsa, birinchi elementni olamiz
    if isinstance(query_msg, list):
        query_msg = query_msg[0]
    query_text = query_msg.content.strip()
    # 2. Queryni bajarish
    tool_output = run_sql_query.invoke({"query": query_text})

    # Xatolik bo'lsa, javob qaytarish
    try:
        parsed_result = json.loads(tool_output)
    except Exception:
        response_data = {
            "answer": f"SQL xatolik yoki natija yo'q: {tool_output}",
            "query": query_text
        }
        return ChatResponse(response=response_data, session_id=request.session_id)

    # 3. Excel uchun sarlavha va ustunlarni dinamik olish
    if not parsed_result:
        data = [["Natija yo'q"]]
    else:
        columns = list(parsed_result[0].keys())
        data = [columns]
        for row in parsed_result:
            data.append([row[col] for col in columns])

    # 4. Foydalanuvchi so‘rovini tahlil qilib, grafik kerakmi aniqlash
    # Oddiy misol: agar "grafik" yoki "diagramma" so‘zi bo‘lsa, grafik chizamiz
    lower_msg = request.message.lower()
    if "grafik" in lower_msg or "diagramma" in lower_msg or "chart" in lower_msg:
        chart_type = "BarChart"  # yoki so‘rovdan aniqlash mumkin
        chart_title = "Natija diagrammasi"
        x_axis = columns[0] if columns else "X"
        y_axis = columns[1] if len(columns) > 1 else "Y"
    else:
        chart_type = None
        chart_title = None
        x_axis = None
        y_axis = None

    chart_info = create_excel_with_chart.invoke({
        "data": data,
        "filename": filename,
        "chart_type": chart_type,
        "chart_title": chart_title,
        "x_axis": x_axis,
        "y_axis": y_axis
    })

    response_data = {
        "answer": f"Natija Excel faylga yozildi: {chart_info}",
        "query": query_text
    }

    return ChatResponse(response=response_data, session_id=request.session_id)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=2000, reload=True)