#!/usr/bin/env python3


"""


AI Task Insight System


Architecture: Memory(8791) -> AI Analysis -> Insights -> SiYuan -> Auto-update every 5min


"""





import os


import sys


import json


import time


import logging


from datetime import datetime, timedelta


from pathlib import Path





# Configuration
import os
API_KEY = os.environ.get("API_SERVER_KEY", "hermes-local-key-2024")



MEMORY_API = "http://192.168.0.101:8791"


SIYUAN_URL = "http://192.168.0.101:6806"


SIYUAN_AUTH = "hermes2026"


NOTEBOOK_ID = "20260613163212-trptglx"


DOC_PATH = "/AI分析报告"


LLM_ENDPOINTS = [
    "http://127.0.0.1:8642/v1/chat/completions",  # 103 local
    "http://192.168.0.101:8642/v1/chat/completions",  # 101 remote
]

# Try 103 Gateway first, fallback to 101

LLM_ENDPOINTS = [

    "http://127.0.0.1:8642/v1/chat/completions",  # 103 local

    "http://192.168.0.101:8642/v1/chat/completions",  # 101 remote

]





# Logging


LOG_DIR = Path(os.environ.get("HERMES_HOME", r"I:\.hermes")) / "logs"


LOG_DIR.mkdir(parents=True, exist_ok=True)


logging.basicConfig(


    level=logging.INFO,


    format="%(asctime)s [%(levelname)s] %(message)s",


    handlers=[


        logging.FileHandler(LOG_DIR / "ai-task-insight.log", encoding="utf-8"),


        logging.StreamHandler()


    ]


)


log = logging.getLogger("ai-task-insight")








def fetch_memories(category=None, limit=100):


    """Fetch memories from Memory API"""


    import urllib.request


    import urllib.parse





    params = {"limit": limit}


    if category:


        params["category"] = category





    url = f"{MEMORY_API}/api/memories?{urllib.parse.urlencode(params)}"





    try:


        req = urllib.request.Request(url)


        with urllib.request.urlopen(req, timeout=10) as resp:


            data = json.loads(resp.read())


            memories = data.get("memories", [])


            log.info(f"Fetched {len(memories)} memories (category={category})")


            return memories


    except Exception as e:


        log.error(f"Failed to fetch memories: {e}")


        return []








def ai_analyze(memories):


    """Use AI to analyze memories and generate insights"""


    import urllib.request





    # Prepare analysis material


    task_items = []


    for m in memories.get("tasks", [])[:20]:


        task_items.append(f"- [{m.get('timestamp_human', '?')}] {m.get('title', 'No title')}")





    project_items = []


    for m in memories.get("projects", [])[:15]:


        project_items.append(f"- [{m.get('timestamp_human', '?')}] {m.get('title', 'No title')}")





    decision_items = []


    for m in memories.get("decisions", [])[:10]:


        decision_items.append(f"- [{m.get('timestamp_human', '?')}] {m.get('title', 'No title')}")





    prompt = f"""You are a task management analyst. Analyze the following data and generate an insight report.





## Recent Task Updates


{chr(10).join(task_items) if task_items else "No recent task data"}





## Recent Project Updates


{chr(10).join(project_items) if project_items else "No recent project data"}





## Recent Decisions


{chr(10).join(decision_items) if decision_items else "No recent decisions"}





Generate a structured insight report with:





1. **System Health Score** (0-100) - Based on task completion rate, blocking, activity


2. **Key Insights** (3-5 items) - Most important findings, each with:


   - Finding content


   - Impact assessment (High/Medium/Low)


   - Recommended action


3. **Task Progress Overview** - Statistics by category


4. **Risk Warnings** - Issues needing attention


5. **Next Steps** - AI-recommended priority actions





Output requirements:


- Use Markdown


- Each insight marked with emoji status


- Be specific with data, not vague


- If data is insufficient, state clearly





Output the report content directly, do not explain the analysis process."""





    # Try multiple LLM endpoints
    for endpoint in LLM_ENDPOINTS:
        try:
            payload = json.dumps({
                "model": "mimo-v2.5-pro",
                "messages": [
                    {"role": "system", "content": "You are a task management analyst focused on extracting actionable insights from data."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 2000
            }).encode("utf-8")

            req = urllib.request.Request(
                endpoint,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {API_KEY}"
                }
            )

            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

                if content:
                    log.info(f"AI analysis complete via {endpoint}, generated {len(content)} chars")
                    return content
                else:
                    log.warning(f"AI returned empty content from {endpoint}")
                    continue

        except Exception as e:
            log.warning(f"LLM endpoint {endpoint} failed: {e}")
            continue

    # All endpoints failed
    log.error("All LLM endpoints failed, using fallback report")
    return generate_fallback_report(memories)






def generate_fallback_report(memories):


    """Generate basic report when AI is unavailable"""


    tasks = memories.get("tasks", [])


    projects = memories.get("projects", [])





    report = f"""# AI Task Insight Report





**Updated**: {datetime.now().strftime('%Y-%m-%d %H:%M')}


**Data Source**: Memory API (8791)


**Status**: AI analysis unavailable, using basic statistics





---





## Data Overview





| Metric | Value |


|--------|-------|


| Task Memories | {len(tasks)} |


| Project Memories | {len(projects)} |





---





## Recent Task Updates





"""





    for m in tasks[:10]:


        title = m.get("title", "No title")[:80]


        ts = m.get("timestamp_human", "?")


        report += f"- [{ts}] {title}\n"





    if not tasks:


        report += "- No recent task data\n"





    report += """





---





## Recent Project Updates





"""





    for m in projects[:10]:


        title = m.get("title", "No title")[:80]


        ts = m.get("timestamp_human", "?")


        report += f"- [{ts}] {title}\n"





    if not projects:


        report += "- No recent project data\n"





    report += """





---





> Note: Gateway not running, cannot perform deep AI analysis. Start 101 Gateway for full insights.


"""





    return report








def update_siyuan(content):


    """Update SiYuan document"""


    import urllib.request


    import http.cookiejar





    cookie_jar = http.cookiejar.CookieJar()


    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))





    try:


        # Login


        login_data = json.dumps({"authCode": SIYUAN_AUTH}).encode("utf-8")


        req = urllib.request.Request(


            f"{SIYUAN_URL}/api/system/loginAuth",


            data=login_data,


            headers={"Content-Type": "application/json"}


        )


        opener.open(req)





        # List documents


        list_data = json.dumps({"notebook": NOTEBOOK_ID, "path": "/"}).encode("utf-8")


        req = urllib.request.Request(


            f"{SIYUAN_URL}/api/filetree/listDocsByPath",


            data=list_data,


            headers={"Content-Type": "application/json"}


        )





        resp = opener.open(req)


        docs = json.loads(resp.read())





        # Delete old document


        for f in docs.get("data", {}).get("files", []):


            if f.get("name") == "AI分析报告":


                doc_id = f.get("id")


                del_data = json.dumps({"id": doc_id}).encode("utf-8")


                req = urllib.request.Request(


                    f"{SIYUAN_URL}/api/block/deleteBlock",


                    data=del_data,


                    headers={"Content-Type": "application/json"}


                )


                try:


                    opener.open(req)


                    log.info(f"Deleted old document: {doc_id}")


                except:


                    pass


                break





        # Create new document


        create_data = json.dumps({


            "notebook": NOTEBOOK_ID,


            "path": DOC_PATH,


            "markdown": content


        }).encode("utf-8")





        req = urllib.request.Request(


            f"{SIYUAN_URL}/api/filetree/createDocWithMd",


            data=create_data,


            headers={"Content-Type": "application/json"}


        )





        resp = opener.open(req)


        result = json.loads(resp.read())





        if result.get("code") == 0:


            doc_id = result.get("data", "")


            log.info(f"Document created: {doc_id}")


            return True


        else:


            log.error(f"Document creation failed: {result}")


            return False





    except Exception as e:


        log.error(f"SiYuan update failed: {e}")


        return False








def run_pipeline():


    """Run the complete analysis pipeline"""


    log.info("=" * 60)


    log.info("Starting AI Task Insight Pipeline")





    # 1. Fetch data


    log.info("Step 1: Fetching memory data...")


    memories = {


        "tasks": fetch_memories(category="task", limit=50),


        "projects": fetch_memories(category="project", limit=50),


        "decisions": fetch_memories(category="decision", limit=20)


    }





    total = sum(len(v) for v in memories.values())


    if total == 0:


        log.warning("No data to analyze, skipping update")


        return





    # 2. AI analysis


    log.info("Step 2: AI analysis...")


    insight = ai_analyze(memories)





    # 3. Generate report


    log.info("Step 3: Generating report...")


    now = datetime.now().strftime("%Y-%m-%d %H:%M")





    if "AI analysis unavailable" in insight:


        report = insight


    else:


        report = f"""# AI Task Insight Report





**Updated**: {now}


**Data Source**: Memory API (8791) -> AI Analysis


**Model**: mimo-v2.5-pro





---





{insight}





---





> Analysis based on {total} memory records | Auto-generated, updates every 5 minutes


"""





    # 4. Write to SiYuan


    log.info("Step 4: Writing to SiYuan...")


    success = update_siyuan(report)





    if success:


        log.info("Pipeline completed successfully!")


    else:


        log.error("Pipeline failed")





    # 5. Save local backup


    backup_dir = Path(os.environ.get("HERMES_HOME", "I:\.hermes")) / "data" / "ai-insights"


    backup_dir.mkdir(parents=True, exist_ok=True)





    backup_file = backup_dir / f"insight_{datetime.now().strftime('%Y%m%d_%H%M')}.md"


    backup_file.write_text(report, encoding="utf-8")


    log.info(f"Local backup: {backup_file}")








if __name__ == "__main__":


    run_pipeline()


