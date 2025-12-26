import pymssql
import pandas as pd
from openai import AzureOpenAI

# ---------- Azure OpenAI Setup ----------
client = AzureOpenAI(
    api_key="<api_key>",
    api_version="<api version>",
    azure_endpoint="<endpoint>"
)
DEPLOYMENT_NAME = "gpt-5-mini"


# ---------- Database Setup ----------
def get_db_connection():
    return pymssql.connect(
        server="<server>",
        user="<user>",
        password="<password>",
        database="<db name>"
    )


# ---------- Generate SQL from Natural Prompt ----------
def generate_sql(prompt: str, table_schema: str):
    system_prompt = f"""
    You are an expert data assistant that converts natural language into valid, safe SQL for Microsoft SQL Server.

    Database schema:
    {table_schema}

    Rules:
    - Only use SELECT queries.
    - Never modify or delete data.
    - Always limit output to 20 rows using TOP or LIMIT.
    - Return only the SQL query text (no markdown, no explanations).
    """

    response = client.chat.completions.create(
        model=DEPLOYMENT_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content.strip()


# ---------- Run the SQL ----------
def run_sql_query(sql: str):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(as_dict=True)
        cursor.execute(sql)
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return "No results found."

        df = pd.DataFrame(rows)
        return df

    except Exception as e:
        return f"❌ SQL Error: {e}"

def get_database_schema():
    conn = get_db_connection()
    cursor = conn.cursor(as_dict=True)
    cursor.execute("""
        SELECT TABLE_NAME, COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        ORDER BY TABLE_NAME, ORDINAL_POSITION
    """)
    rows = cursor.fetchall()
    conn.close()

    schema = {}
    for row in rows:
        table = row["TABLE_NAME"]
        col = row["COLUMN_NAME"]
        schema.setdefault(table, []).append(col)

    # Convert to a nice readable string for GPT
    schema_text = "\n".join([f"{t}: {', '.join(c)}" for t, c in schema.items()])
    return schema_text


# ---------- Main Console Loop ----------
if __name__ == "__main__":
    print("AI Data Assistant connected to your database.")
    print("Type 'exit' anytime to quit.\n")

    # Optional: minimal schema reference (you can expand this)
    table_schema = get_database_schema()

    while True:
        user_prompt = input("Ask your data question: ")
        if user_prompt.lower().strip() in ["exit", "quit"]:
            print("Goodbye!")
            break

        print("\nGenerating SQL from your question...")
        sql_query = generate_sql(user_prompt, table_schema)
        print(f"Generated SQL:\n{sql_query}\n")

        print("Running query")
        result = run_sql_query(sql_query)

        print("\nResult:")
        print(result)
        print("-" * 80)
